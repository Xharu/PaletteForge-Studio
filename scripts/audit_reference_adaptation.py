"""Produce 10E.4.1 evidence with the unchanged reference engine."""

from dataclasses import asdict, replace
from hashlib import sha256
from io import BytesIO
import csv
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw

from app.art_directions import ART_DIRECTIONS
from app.generation_context import context_from_reference
from app.guidance import CreativeSettings
from app.reference_analysis import analyze_reference
from app.reference_generation import generate_kit, generate_resource

ROOT = Path("outputs/reference_studio")
OUT = ROOT / "10E.4.1"
STEPS = (0, 25, 50, 75, 100)
PARAMETERS = {
    "style_strength": "Factor de interpolación",
    "composition_strength": "Factor de posición, margen y escala",
    "density": "Cantidad de trazos o ventanas y retícula",
    "geometry": "Inclinación o alcance de trazos ornamentales",
    "spacing": "Separación de botones y módulos",
    "scale": "Huella de motivos, retícula o ciudad",
    "horizontal_bias": "Traslación lateral de grupos habilitados",
    "vertical_bias": "Traslación vertical de grupos habilitados",
    "margin": "Margen editorial, sin consumo en Title/HUD",
    "variation_x": "Desplazamiento aleatorio horizontal desactivado",
    "variation_y": "Desplazamiento aleatorio vertical desactivado",
}
OBSERVATIONS = {
    "style_strength": "Coincide con el escalado de ornamentación y espaciado",
    "composition_strength": "Se conserva la estructura temática y cambian anclas locales",
    "density": "Redondeos convierten la respuesta en detalles discretos",
    "geometry": "Se ve en los trazos secundarios, no reconstruye líneas fuente",
    "spacing": "Pequeñas separaciones en navegación o slots",
    "scale": "Huella visible en mapas y motivos; puede superar al movimiento de bloques",
    "horizontal_bias": "Curves desplaza grupos a la izquierda; Grid tiene menor sesgo",
    "vertical_bias": "Se aplica a grupos habilitados; el panel central ORBIT Title solo se mueve en x",
    "margin": "Sin efecto directo en los recursos comparados",
    "variation_x": "Cero en todos los casos controlados",
    "variation_y": "Cero en todos los casos controlados",
}


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def tile_sheet(name, rows, size=(350, 197)):
    width, height = size
    cols = max(map(len, rows))
    page = Image.new("RGB", (cols * (width + 12) + 12, len(rows) * (height + 36) + 12), "#191C20")
    draw = ImageDraw.Draw(page)
    for row, entries in enumerate(rows):
        for col, (label, path) in enumerate(entries):
            x, y = 12 + col * (width + 12), 12 + row * (height + 36)
            draw.text((x, y), label, fill="#F1EEE8")
            with Image.open(path) as item:
                item.thumbnail(size, Image.Resampling.LANCZOS)
                page.paste(item, (x + (width - item.width) // 2, y + 22))
    page.save(OUT / "comparisons" / f"{name}.png")


def measure(a, b, map_path=None):
    with Image.open(a) as first, Image.open(b) as second:
        x, y = np.asarray(first, dtype=np.int16), np.asarray(second, dtype=np.int16)
        counts = [{''.join('%02X' % c for c in rgb): n for n, rgb in img.getcolors(6)}
                  for img in (first, second)]
    delta = np.abs(x - y)
    changed = np.any(delta, axis=-1)
    h, w = changed.shape
    regions = [[float(changed[r*h//3:(r+1)*h//3, c*w//4:(c+1)*w//4].mean() * 100)
                for c in range(4)] for r in range(3)]
    tv = sum(abs(counts[0].get(key, 0) - counts[1].get(key, 0)) for key in counts[0].keys() | counts[1].keys())
    ys, xs = np.where(changed)
    if map_path:
        signal = np.zeros((h, w, 3), dtype=np.uint8)
        signal[changed] = (130, 39, 17)
        signal[:, :, 0] += (delta.max(axis=2) * .45).astype(np.uint8)
        signal[:, :, 1] += (delta.max(axis=2) * .65).astype(np.uint8)
        Image.fromarray(signal).save(map_path)
    return {"pixels_changed_pct": float(changed.mean() * 100), "rgb_mae": float(delta.mean()),
            "rgb_mse": float(np.square(delta, dtype=np.float64).mean()), "regions_3x4_changed_pct": regions,
            "changed_bbox_xyxy": [int(xs.min()), int(ys.min()), int(xs.max()+1), int(ys.max()+1)] if xs.size else None,
            "histogram_rgb_counts": counts, "histogram_total_variation_pct": float(tv / changed.size * 50)}


def render(folder, label, analysis, settings, kind, records):
    context = context_from_reference(analysis, settings)
    resource = generate_resource(context, kind)
    path = OUT / folder / f"{label}-{kind}.png"
    path.write_bytes(resource.png)
    spec = resource.manifest
    with Image.open(BytesIO(resource.png)) as im:
        im.verify()
    assert spec["palette"] == analysis["palette"] and not spec["auxiliary_colors"]
    assert spec["contrast_summary"]["min_ratio"] >= 4.5 and spec["files"][0]["width"] == 1920
    assert spec["files"][0]["height"] == 1080
    records[str(path.relative_to(OUT))] = {
        **spec, "sha256": sha256(resource.png).hexdigest(),
    }
    return path


def synthetic_cases():
    y, x = np.mgrid[:160, :160]
    coords = {
        "center": np.maximum(abs(x-79.5), abs(y-79.5)),
        "left": np.maximum(abs(x-42.5), abs(y-79.5)),
        "right": np.maximum(abs(x-116.5), abs(y-79.5)),
        "dense": ((x//4 + (y//4)*5) % 9) * 256 + (y*160+x)/25600,
        "sparse": np.maximum(abs(x-79.5), abs(y-79.5)),
        "horizontal": y*160+x,
        "vertical": x*160+y,
        "diagonal": (x-y)*256+x,
    }
    colors = np.array([(18, 25, 36), (56, 68, 86), (154, 96, 73), (88, 127, 140), (201, 191, 172)], dtype=np.uint8)
    shares = np.array([12800, 5120, 3072, 2560, 2048])
    expected_counts = {tuple(int(channel) for channel in color): int(count) for color, count in zip(colors, shares)}
    for name, key in coords.items():
        order = np.argsort(key.ravel(), kind="stable")
        counts = shares if name in ("horizontal", "vertical", "diagonal") else shares[::-1]
        chosen = colors if name in ("horizontal", "vertical", "diagonal") else colors[::-1]
        pixels = np.empty((25600, 3), dtype=np.uint8)
        pixels[order] = np.repeat(chosen, counts, axis=0)
        if name == "sparse":
            pixels = np.roll(pixels.reshape((160, 160, 3)), 40, axis=0).reshape((-1, 3))
        path = OUT / "references" / f"{name}.png"
        with Image.fromarray(pixels.reshape((160, 160, 3))) as image:
            assert {rgb: count for count, rgb in image.getcolors(5)} == expected_counts
            image.save(path)
        yield name, path


def main():
    for folder in ("references", "grid", "curves", "influence", "five-directions", "difference-maps", "metrics", "comparisons"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    records, analyses, comparisons, auto, parameters = {}, {}, {}, {}, []
    matrices, ladders = {}, []
    direct = tuple(zip("ABC", ("palette", "style", "composition"), (0, 100, 100)))
    for name in ("grid", "curves"):
        source = ROOT / "10E.3" / "references" / f"{name}.png"
        (OUT / "references" / f"{name}.png").write_bytes(source.read_bytes())
        analysis = analyses[name] = analyze_reference(source.read_bytes())
        base_context = context_from_reference(analysis)
        rec = asdict(base_context.recommendation)
        for row in rec["ranking"]:
            row["contributions"] = {label: value * weight for label, value, weight in row["factors"]}
        auto[name] = {"signals": asdict(base_context.visual), **rec}
        for kind in ("title", "hud"):
            paths = {label: render(name, label, analysis, CreativeSettings(level=level, influence=inf), kind, records)
                     for label, level, inf in direct}
            matrices[name, kind] = [(f"{name} {label} {level}", paths[label]) for label, level, _ in direct]
            assert {records[str(p.relative_to(OUT))]["variant"] for p in paths.values()} == {base_context.theme}
            for left, right in ("AB", "BC", "AC"):
                slug = f"{name}-{kind}-{left}{right}"
                comparisons[slug] = measure(paths[left], paths[right], OUT / "difference-maps" / f"{slug}.png")
            for level, end in (("style", "B"), ("composition", "C")):
                seq = [paths["A"]] + [
                    render("influence", f"{name}-{level}-{inf}", analysis,
                           CreativeSettings(level=level, influence=inf), kind, records) for inf in STEPS[:-1][1:]
                ] + [paths[end]]
                zero = generate_resource(context_from_reference(analysis, CreativeSettings(level=level)), kind)
                assert paths["A"].read_bytes() == zero.png
                for i, path in enumerate(seq):
                    comparisons[f"influence/{name}/{kind}/{level}/{STEPS[i]}"] = {
                        "from_zero": measure(seq[0], path),
                        "from_previous": measure(seq[i-1], path) if i else None,
                    }
                    get = lambda p: records[str(p.relative_to(OUT))]["render_parameters"]
                    for key, value in get(path).items():
                        assert np.isclose(value, get(seq[0])[key] + (get(seq[-1])[key] - get(seq[0])[key]) * STEPS[i]/100)
                ladders.append([(f"{name} {kind} {level} {inf}%", p) for inf, p in zip(STEPS, seq)])
        guides = [asdict(context_from_reference(analysis, CreativeSettings(level=l, influence=i)).guide)
                  for _, l, i in direct]
        for key, element in PARAMETERS.items():
            a, b, c = [guide[key] for guide in guides]
            parameters.append([name, key, a, a, b, c, abs(b-a), abs(c-a), abs(c-b),
                               (b-a)/abs(a) if a else None, (c-a)/abs(a) if a else None, element, OBSERVATIONS[key]])

    five = []
    for theme in ART_DIRECTIONS:
        row = []
        for kind in ("title", "hud"):
            a = render("five-directions", f"{theme}-A", analyses["grid"], CreativeSettings(theme=theme), kind, records)
            c = render("five-directions", f"{theme}-C", analyses["grid"],
                       CreativeSettings(theme=theme, level="composition", influence=100), kind, records)
            comparisons[f"five/{theme}/{kind}"] = measure(a, c)
            row.extend([(f"{theme} {kind} A", a), (f"{theme} {kind} C", c)])
        five.append(row)

    synthetic = {}
    synthetic_rows = []
    neutral_hashes = set()
    chromatic = analyses["grid"]
    for name, path in synthetic_cases():
        measured = analyses[name] = analyze_reference(path.read_bytes())
        controlled = {**measured, **{key: chromatic[key] for key in ("palette", "roles", "features")}}
        ctx = context_from_reference(controlled, CreativeSettings(theme="ORBIT", level="composition", influence=100))
        a = render("influence", f"controlled-{name}-0", controlled, CreativeSettings(theme="ORBIT"), "title", records)
        c = render("influence", f"controlled-{name}-100", controlled, ctx.settings, "title", records)
        neutral_hashes.add(sha256(a.read_bytes()).hexdigest())
        comparisons[f"controlled/{name}"] = measure(a, c)
        synthetic[name] = {"palette_exact_from_extraction": measured["palette"] == chromatic["palette"],
                           "signals": asdict(ctx.visual), "guide": records[str(c.relative_to(OUT))]["render_parameters"]}
        synthetic_rows.append([(name, path), ("ORBIT A", a), ("ORBIT C", c)])
    assert len(neutral_hashes) == 1
    for left, right in (("left", "right"), ("dense", "center"), ("horizontal", "vertical"), ("horizontal", "diagonal")):
        find = lambda n: OUT / "influence" / f"controlled-{n}-100-title.png"
        comparisons[f"controlled/{left}-vs-{right}/composition"] = measure(find(left), find(right))

    with (OUT / "metrics" / "parameters.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("reference", "parameter", "base", "A", "B", "C", "abs_B_A", "abs_C_A", "abs_C_B",
                         "relative_B_A", "relative_C_A", "expected_effect", "observed_effect"))
        writer.writerows(parameters)
    tile_sheet("grid-title", [matrices["grid", "title"]], (540, 304))
    tile_sheet("curves-title", [matrices["curves", "title"]], (540, 304))
    tile_sheet("hud", [matrices[n, "hud"] for n in ("grid", "curves")], (540, 304))
    tile_sheet("influence", ladders, (300, 169))
    tile_sheet("five-directions", five)
    tile_sheet("controlled-references", synthetic_rows, (315, 180))
    tile_sheet("difference-overview", [
        [(f"{name} {kind} {pair}", OUT / "difference-maps" / f"{name}-{kind}-{pair}.png")
         for pair in ("AB", "BC", "AC")] for name, kind in matrices
    ])
    kit = generate_kit(context_from_reference(analyses["grid"]))
    with ZipFile(BytesIO(kit.zip_bytes)) as archive:
        assert archive.testzip() is None
        rgba = {}
        for file in ("card.png", "components.png"):
            with Image.open(BytesIO(archive.read(file))) as item:
                alpha = item.getchannel("A").histogram()
                assert item.mode == "RGBA" and alpha[0] and alpha[255] and not any(alpha[1:255])
                rgba[file] = {"size": item.size, "alpha": [0, 255]}
    save_json(OUT / "metrics" / "analysis.json", analyses)
    save_json(OUT / "metrics" / "auto.json", auto)
    save_json(OUT / "metrics" / "render-manifests.json", records)
    save_json(OUT / "metrics" / "comparisons.json", comparisons)
    save_json(OUT / "metrics" / "controls.json", {"same_source_histogram": True,
                                                  "same_palette_only_hash": next(iter(neutral_hashes)),
                                                  "frozen_chromatic_context": synthetic,
                                                  "strict_kit_integrity": rgba, "ssim": None})
    print(f"{len(records)} PNG registrados, {len(comparisons)} comparaciones")


if __name__ == "__main__":
    main()
