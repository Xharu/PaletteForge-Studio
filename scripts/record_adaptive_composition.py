"""Reproduce the visual, descriptor and compatibility evidence of 10E.4.2."""

from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw

from app.art_directions import ART_DIRECTIONS
from app.assets import build_asset_kit_bundle
from app.generation_context import context_from_reference
from app.guidance import CreativeSettings
from app.print_poster import render_print_poster
from app.reference_analysis import analyze_reference
from app.reference_generation import generate_resource
from app.render import render_basic_poster, render_hud_screen, render_title_screen
from app.repository import ArtworkRepository

ROOT = Path("outputs/reference_studio")
OUT = ROOT / "10E.4.2"
PREVIOUS = ROOT / "10E.4.1"
BASELINE = ROOT / "10E.4" / "validation" / "historical-compatibility.json"


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")


def sheet(name, rows, cell=(370, 218)):
    width, height = cell
    page = Image.new("RGB", (max(map(len, rows))*(width+12)+12, len(rows)*(height+28)+12), "#171B20")
    draw = ImageDraw.Draw(page)
    for i, row in enumerate(rows):
        for j, (label, path) in enumerate(row):
            x, y = j*(width+12)+12, i*(height+28)+12
            draw.text((x, y), label, fill="#F1EEE8")
            with Image.open(path) as im:
                im.thumbnail(cell, Image.Resampling.LANCZOS)
                page.paste(im, (x+(width-im.width)//2, y+22))
    page.save(OUT / "comparisons" / f"{name}.png")


def rgb_difference(left, right):
    with Image.open(left) as a, Image.open(right) as b:
        x, y = np.asarray(a, dtype=np.int16), np.asarray(b, dtype=np.int16)
        return {"pixels_changed_pct": float(np.any(x != y, axis=2).mean()*100),
                "mean_rgb_error": float(np.abs(x-y).mean())}


def render(folder, slug, analysis, theme, level, influence, kind, metrics):
    started = perf_counter()
    context = context_from_reference(analysis, CreativeSettings(theme=theme, level=level, influence=influence))
    asset = generate_resource(context, kind)
    ms = (perf_counter() - started) * 1000
    target = OUT / folder / f"{slug}-{kind}.png"
    target.write_bytes(asset.png)
    data = asset.manifest
    assert data["palette"] == analysis["palette"] and not data["auxiliary_colors"]
    profile = data["visual_profile"]
    metrics[target.relative_to(OUT).as_posix()] = {
        "settings": asdict(context.settings), "theme": context.theme, "orientation": profile.get("orientation"),
        "composition": data["composition"], "parameters": data["render_parameters"],
        "wall_ms": round(ms, 3), "bytes": len(asset.png), "sha256": sha256(asset.png).hexdigest(),
        "min_text_contrast": data["contrast_summary"]["min_ratio"],
    }
    return target


def spatial_inputs():
    from PIL import ImageOps

    names = ("center", "left", "right", "dense", "sparse", "horizontal", "vertical", "diagonal")
    for name in names:
        source = PREVIOUS / "references" / f"{name}.png"
        target = OUT / "orientation" / f"{name}.png"
        target.write_bytes(source.read_bytes())
        yield name, target
    with Image.open(PREVIOUS / "references" / "diagonal.png") as source:
        target = OUT / "orientation" / "diagonal-flipped.png"
        ImageOps.mirror(source).save(target)
    yield "diagonal-flipped", target

    # Equal source histograms. Shifting rows changes the coherence of the
    # regular grid while retaining the color count of each row.
    ordered = np.tile(np.repeat(np.arange(5), 4), (160, 8))
    rgb = np.array(((18,25,36), (56,68,86), (154,96,73), (88,127,140), (201,191,172)), dtype=np.uint8)
    for name, phase in (("regular", np.zeros(160, dtype=int)), ("irregular", (np.arange(160)**2//11) % 20)):
        rolls = ((np.arange(160)//8)*4 + phase) % 20
        indices = tuple(np.roll(column, shift) for column, shift in zip(ordered, rolls))
        target = OUT / "orientation" / f"{name}.png"
        Image.fromarray(rgb[np.array(indices)]).save(target)
        yield name, target


def historical_regression():
    from fastapi.testclient import TestClient
    from app.main import app

    expected = json.loads(BASELINE.read_text(encoding="utf-8"))
    repo = ArtworkRepository.from_files()
    art, palette = repo.get_artwork(141168), repo.get_palette(141168)
    digests = {}
    with Image.open(repo.get_cached_image_path(141168)) as source:
        for variant in ART_DIRECTIONS:
            outputs = {}
            for key, function in (("title", render_title_screen), ("hud", render_hud_screen)):
                image, *_ = function(art, palette, variant=variant)
                outputs[key] = sha256(image.tobytes()).hexdigest()
            for key, function in (("poster", render_basic_poster), ("print", render_print_poster)):
                image, *_ = function(art, palette, source, variant=variant)
                outputs[key] = sha256(image.tobytes()).hexdigest()
            data = build_asset_kit_bundle(art, palette, variant=variant)["zip_bytes"]
            with ZipFile(BytesIO(data)) as kit:
                for member in ("card.png", "loading.png", "components.png"):
                    outputs[member] = sha256(kit.read(member)).hexdigest()
            outputs["kit.zip"] = sha256(data).hexdigest()
            digests[variant] = outputs
    assert digests == expected["render_fingerprints"]
    http = {}
    with TestClient(app) as client:
        for path in expected["http_responses"]:
            if path == "POST /v1/predictions":
                response = client.post("/v1/predictions", json={
                    "colors": [row["hex"] for row in palette["palette"]],
                    "shares": [row["share"] for row in palette["palette"]],
                })
            else:
                response = client.get(path)
            http[path] = {"status": response.status_code, "sha256": sha256(response.content).hexdigest(),
                          "type": response.headers.get("Content-Type")}
    assert http == expected["http_responses"]
    return {"baseline": expected["baseline"], "matched_renders": sum(map(len, digests.values())),
            "matched_http": len(http), "render_fingerprints": digests, "http_responses": http}


def main():
    for folder in ("orientation", "grid", "curves", "layouts", "five-directions", "influence", "comparisons", "metrics", "regression"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    settings = (("A", "palette", 0), ("B", "style", 100), ("C", "composition", 100))
    metrics, comparisons, recs = {}, {}, {}
    old = json.loads((PREVIOUS / "metrics" / "auto.json").read_text(encoding="utf-8"))
    matrix, pinned_rows = {}, []
    for name in ("grid", "curves"):
        source = ROOT / "10E.3" / "references" / f"{name}.png"
        analysis = analyze_reference(source.read_bytes())
        recs[name] = {"before": old[name]["ranking"],
                      "after": asdict(context_from_reference(analysis).recommendation),
                      "structure": analysis["visual"]["structure"], "palette": analysis["palette"]}
        for theme in ("AUTO", old[name]["recommended"]):
            for kind in ("title", "hud"):
                paths = {}
                for label, level, influence in settings:
                    slug = label if theme == "AUTO" else f"{theme}-{label}"
                    paths[label] = render(name, slug, analysis, theme, level, influence, kind, metrics)
                for a, b in ("AB", "BC", "AC"):
                    comparisons[f"{name}/{theme}/{kind}/{a}{b}"] = rgb_difference(paths[a], paths[b])
                if theme == "AUTO":
                    matrix[name, kind] = [(f"{name} {label}", path) for label, path in paths.items()]
                else:
                    original = PREVIOUS / name / f"B-{kind}.png"
                    pinned_rows.append([(f"{name} {kind} 10E.4.1 Style", original),
                                        (f"{theme} Style actualizado", paths["B"]),
                                        (f"{theme} Composition actualizado", paths["C"])])
    for name in ("grid", "curves"):
        sheet(f"{name}-title", [matrix[name, "title"]], (510, 290))
    sheet("hud", [matrix[name, "hud"] for name in ("grid", "curves")])
    sheet("orbit-fix", pinned_rows[:2], (540, 305))
    sheet("before-after", pinned_rows)

    grid = analyze_reference((ROOT / "10E.3/references/grid.png").read_bytes())
    profiles = {}
    orientation_rows, spatial_rows = [], []
    for index, (name, path) in enumerate(spatial_inputs()):
        analysis = analyze_reference(path.read_bytes())
        structure = analysis["visual"]["structure"]
        profiles[name] = structure
        if index % 4 == 0:
            orientation_rows.append([])
        orientation_rows[-1].append((f"{name} / {structure['orientation']}", path))
        controlled = {**analysis, **{key: grid[key] for key in ("palette", "roles", "features")}}
        result = render("layouts", name, controlled, "ORBIT", "composition", 100, "title", metrics)
        spatial_rows.append([(name, path), ("ORBIT / Composition", result)])
    sheet("orientation", orientation_rows, (160, 160))
    sheet("spatial-controls", spatial_rows, (330, 186))
    write_json(OUT / "orientation" / "profiles.json", profiles)

    theme_rows, layout_rows, influence_rows = [], [], []
    for theme in ART_DIRECTIONS:
        for kind in ("title", "hud"):
            row = [(f"{theme} {kind} {label}", render("five-directions", f"{theme}-{label}", grid, theme, level,
                                                    influence, kind, metrics)) for label, level, influence in settings]
            theme_rows.append(row)
            profile_cases = (
                {**profiles["center"], "orientation": "mixed", "openness": 0., "modularity": 0.},
                profiles["left"],
                {**profiles["vertical"], "mass_center": {"x": .5, "y": .5}},
                profiles["diagonal"],
                profiles["dense"],
                {**profiles["center"], "orientation": "mixed", "openness": .8, "modularity": 0.},
            )
            chosen = {}
            for index, profile in enumerate(profile_cases):
                isolated = {**grid, "visual": {**grid["visual"], "structure": profile}}
                plan = context_from_reference(isolated, CreativeSettings(theme=theme, level="composition", influence=100)).composition
                if plan.strategy.key not in chosen:
                    chosen[plan.strategy.key] = render("layouts", f"{theme}-{index}", isolated, theme,
                                                       "composition", 100, kind, metrics)
            assert len(chosen) == 3, (theme, kind, tuple(chosen))
            layout_rows.append([(f"{theme} {kind} / {name}", path) for name, path in chosen.items()])
            for level in ("style", "composition"):
                steps = [(f"{theme} {kind} {level} {value}%", render("influence", f"{theme}-{level}-{value}", grid,
                                                                    theme, level, value, kind, metrics))
                         for value in (0, 25, 50, 75, 100)]
                if theme in ("ORBIT", "ELYSIUM"):
                    influence_rows.append(steps)
    sheet("five-directions", theme_rows, (390, 220))
    sheet("strategies", layout_rows, (390, 220))
    sheet("influence", influence_rows, (300, 169))
    write_json(OUT / "metrics" / "parameters-and-strategies.json", metrics)
    write_json(OUT / "metrics" / "differences.json", comparisons)
    write_json(OUT / "metrics" / "auto-before-after.json", recs)
    write_json(OUT / "regression" / "historical.json", historical_regression())
    print(f"{len(metrics)} renders y 40 + 26 coincidencias históricas")


if __name__ == "__main__":
    main()
