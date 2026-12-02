"""Benchmark a single loopback worker with synthetic data and sampled process RSS."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from threading import Event, Thread
from time import perf_counter, sleep


def serve(port: int) -> None:
    started = perf_counter()
    from app.main import ArtworkRepository, ModelsService, app
    import uvicorn

    print(json.dumps({"pid": os.getpid(), "imports_ms": (perf_counter() - started) * 1000}), flush=True)
    for name, cls in (("data", ArtworkRepository), ("models", ModelsService)):
        original = cls.from_files

        def timed(*args, _original=original, _name=name, **kwargs):
            start = perf_counter()
            result = _original(*args, **kwargs)
            import psutil
            print(json.dumps({_name + "_ms": (perf_counter()-start)*1000,
                              _name + "_rss_mib": psutil.Process().memory_info().rss/2**20}), flush=True)
            return result

        cls.from_files = timed
    uvicorn.run(app, host="127.0.0.1", port=port, workers=1, proxy_headers=False,
                access_log=False, timeout_keep_alive=5, log_level="warning")


def make_inputs() -> tuple[bytes, bytes, bytes]:
    import numpy as np
    from PIL import Image

    source = Path("outputs/reference_studio/10E.3/references/grid.png").read_bytes()
    with Image.open(BytesIO(source)) as image, BytesIO() as output:
        image.resize((4000, 3000), Image.Resampling.NEAREST).save(output, "PNG")
        large = output.getvalue()
    pixels = np.random.default_rng(42).integers(0, 256, size=(3000, 4000, 3), dtype=np.uint8)
    with Image.fromarray(pixels) as image:
        for quality in (89, 88, 87, 86):
            with BytesIO() as output:
                image.save(output, "JPEG", quality=quality)
                near_limit = output.getvalue()
                if 8_000_000 < len(near_limit) <= 10_000_000:
                    return source, large, near_limit
    raise RuntimeError("The bounded synthetic JPEG did not fit the target byte range")


def run(profile: str, port: int, output: Path, limit: float) -> None:
    import psutil
    import requests

    data, large, near_limit = make_inputs()
    session = requests.Session()
    site = f"http://127.0.0.1:{port}"
    # Credentials exist only in this test process and its one loopback child.
    token = secrets.token_urlsafe(32)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
           "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
           "PALETTEFORGE_CLOUD_MODE": "true" if profile == "cloud-budget" else "false",
           "PALETTEFORGE_REFERENCE_TOKEN": token if profile != "baseline" else ""}
    monitored = []
    stopped = Event()
    exceeded = Event()
    diagnostics = {}
    provider_limit = Path("/sys/fs/cgroup/memory.max")
    before_host = psutil.virtual_memory().available/2**20
    launched = perf_counter()
    with subprocess.Popen([sys.executable, "-m", "scripts.measure_cloud_candidate", "--serve", "--port", str(port)],
                          env=env, stdout=subprocess.PIPE, text=True, encoding="utf-8") as child:
        try:
            assert child.stdout is not None
            rows = iter(child.stdout.readline, "")

            def read_startup() -> None:
                for row in rows:
                    diagnostics.update(json.loads(row))

            reader = Thread(target=read_startup, daemon=True)
            reader.start()

            def sample() -> None:
                while not stopped.is_set():
                    for process in psutil.Process(child.pid).children(recursive=True) + [psutil.Process(child.pid)]:
                        try:
                            rss = process.memory_info().rss/2**20
                            monitored.append((perf_counter(), process.pid, rss))
                            if rss >= limit:
                                exceeded.set()
                        except psutil.NoSuchProcess:
                            pass
                    stopped.wait(.005)

            monitor = Thread(target=sample, daemon=True)
            monitor.start()
            startup_deadline = launched + 120
            while perf_counter() < startup_deadline:
                if child.poll() is not None:
                    raise RuntimeError("The loopback worker exited during startup")
                try:
                    if session.get(site+"/v1/artworks", params={"limit": 1}, timeout=.5).ok:
                        break
                except requests.RequestException:
                    pass
                sleep(.05)
            else:
                raise RuntimeError("The worker did not reach its first successful HTTP response")
            startup = (perf_counter()-launched)*1000
            process = psutil.Process(diagnostics["pid"])

            def snapshot():
                info = process.memory_info()
                cpu = process.cpu_times()
                return {"rss_mib": info.rss/2**20, "os_working_set_peak_mib": getattr(info, "peak_wset", 0)/2**20 or None,
                        "cpu_seconds": cpu.user+cpu.system}

            before = snapshot()
            requests_log = []

            def post(path, blob, *, original=False, authenticate=True):
                parts = {"image": ("synthetic.bin", blob)}
                options = {"expected_sha256": sha256(blob).hexdigest()}
                if path not in ("analyze", "predictions"):
                    options.update(theme="ORBIT", influence=75, level="composition", include_original=original)
                begin = perf_counter()
                result = requests.post(site+"/v1/reference/"+path, files=parts, data={"options": json.dumps(options)},
                                       headers={"Authorization": "Bearer "+token} if authenticate else {}, timeout=(3, 70))
                end = perf_counter()
                return {"route": path, "ms": (end-begin)*1000, "bytes_in": len(blob), "bytes_out": len(result.content),
                        "status": result.status_code, "code": result.json().get("error", {}).get("code")
                        if result.status_code >= 400 else None,
                        "retry_after_s": int(result.headers.get("Retry-After", "0")) or None,
                        "rss_peak_sample_mib": max((rss for when, pid, rss in monitored
                                                    if pid == process.pid and begin <= when <= end), default=None)}

            cases = [(path, data, False, 3) for path in (
                "analyze", "theme.png?screen=title", "theme.png?screen=hud", "assets/card.png", "assets/components.png",
                "poster.png", "print.png", "assets.zip", "predictions")]
            cases.extend([("analyze", near_limit, False, 1), ("analyze", large, False, 1),
                          ("print.png", large, True, 1), ("analyze", b"not a raster", False, 1)])
            if profile == "cloud-budget":
                requests_log.append(post("analyze", data, authenticate=False))
                for _ in range(8):
                    item = post("print.png", data)
                    requests_log.append(item)
                    if item["status"] == 429:
                        sleep(item["retry_after_s"])
                        requests_log.append(post("print.png", data))
                        break
                    if exceeded.is_set():
                        break
            else:
                for path, blob, original, repeat in cases:
                    for _ in range(repeat):
                        if exceeded.is_set():
                            break
                        requests_log.append(post(path, blob, original=original))
            if profile == "candidate" and not exceeded.is_set():
                requests_log.append(post("analyze", data, authenticate=False))
                for parallel in (2, 3, 4):
                    with ThreadPoolExecutor(max_workers=parallel) as pool:
                        rows = list(pool.map(lambda _: post("print.png", large, original=True), range(parallel)))
                    requests_log.extend({**item, "parallel": parallel} for item in rows)
                    if exceeded.is_set():
                        break
                requests_log.append(post("analyze", data))
            sleep(.5)
            sample_by_pid = {}
            for _, pid, value in monitored:
                sample_by_pid[pid] = max(sample_by_pid.get(pid, 0), value)
            report = {"profile": profile, "python": sys.version.split()[0], "platform": sys.platform,
                      "workers": 1, "numeric_threads": 1, "sample_period_ms": 5, "rss_stop_mib": limit,
                      "rss_stop_reached": exceeded.is_set(), "host_available_before_mib": before_host,
                      "cgroup_memory_max_bytes": provider_limit.read_text().strip() if provider_limit.exists() else None,
                      "cgroup_memory_peak_bytes": Path("/sys/fs/cgroup/memory.peak").read_text().strip()
                      if Path("/sys/fs/cgroup/memory.peak").exists() else None,
                      "startup": {key: value for key, value in diagnostics.items() if key != "pid"},
                      "first_http_ms": startup, "idle": before, "after": snapshot(),
                      "worker_peak_sample_mib": sample_by_pid.get(process.pid),
                      "launcher_peak_sample_mib": sample_by_pid.get(child.pid) if child.pid != process.pid else None,
                      "requests": requests_log}
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
            print(json.dumps({"profile": profile, "requests": len(requests_log), "peak_rss_mib": report["worker_peak_sample_mib"]}))
        finally:
            stopped.set()
            for process in psutil.Process(child.pid).children(recursive=True):
                try:
                    process.terminate()
                except psutil.NoSuchProcess:
                    pass
            if child.poll() is None:
                child.terminate()
            child.wait(timeout=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--port", type=int, default=8260)
    parser.add_argument("--profile", choices=("baseline", "candidate", "cloud-budget"), default="candidate")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--rss-stop-mib", type=float, default=480)
    args = parser.parse_args()
    if args.serve:
        serve(args.port)
    elif args.output is None:
        parser.error("--output is required")
    else:
        run(args.profile, args.port, args.output, args.rss_stop_mib)
