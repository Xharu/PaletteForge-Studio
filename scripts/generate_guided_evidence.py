"""Create 10E.3 evidence from two synthetic references and measure local render timings."""

from __future__ import annotations

import json
from dataclasses import asdict, replace
from io import BytesIO
from pathlib import Path
from time import perf_counter
from typing import Callable, TypeVar

import psutil
from PIL import Image, ImageDraw, ImageOps

from app.art_directions import ART_DIRECTIONS
from app.config import OUTPUTS_DIR
from app.generation_context import context_from_reference
from app.guidance import CreativeContent, CreativeSettings
from app.reference_analysis import analyze_reference
from app.reference_generation import GuidedResource, generate_kit, generate_resource
from app.render import POSTER_BG, POSTER_MUTED, POSTER_TEXT, get_font, image_to_png_bytes, save_png_atomic
from scripts.generate_asset_kits import _atomic_write_bytes

OUTPUT = OUTPUTS_DIR / "reference_studio" / "10E.3"
T = TypeVar("T")


def synthetic_reference(geometry: str) -> bytes:
    """Original test patterns with intentionally different spatial structures."""
    if geometry not in ("grid", "curves"):
        raise ValueError("Unknown reference pattern")
    if geometry == "grid":
        rgb = ((15, 22, 33), (53, 67, 87), (209, 112, 67), (79, 164, 184), (238, 226, 200))
        picture = Image.new("RGB", (480, 300), rgb[0])
        draw = ImageDraw.Draw(picture)
        draw.polygon([(242, 0), (480, 0), (480, 300), (135, 300)], fill=rgb[1])
        for row in range(12):
            for col in range(15):
                x, y = 37+28*col, 22+23*row
                if x > 126 or row % 3 == 0:
                    color = rgb[(row+col*2) % 5]
                    draw.rectangle((x, y, x+14+(row*7+col*3)%9, y+10), fill=color)
        draw.line([(10, 268), (177, 241), (301, 41), (459, 41)], fill=rgb[2], width=6)
    else:
        rgb = ((18, 25, 29), (64, 86, 76), (106, 142, 127), (184, 205, 171), (245, 232, 207))
        picture = Image.new("RGB", (330, 450), rgb[0])
        draw = ImageDraw.Draw(picture)
        for bounds, color in [
            ((-150, 51, 260, 522), rgb[1]), ((-122, 110, 236, 479), rgb[2]),
            ((-108, 147, 187, 406), rgb[3]), ((40, 207, 129, 294), rgb[4]),
        ]:
            draw.ellipse(bounds, fill=color)
    return image_to_png_bytes(picture)


def _json(path: Path, value) -> None:
    _atomic_write_bytes(path, (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode("utf-8"))


def _sheet(name: str, title: str, description: str, panels: list[tuple[str, GuidedResource]]) -> None:
    columns = min(3, len(panels))
    rows = (len(panels)+columns-1)//columns
    sheet = Image.new("RGB", (1240, 113+rows*258), POSTER_BG)
    draw = ImageDraw.Draw(sheet)
    head = get_font(27, role="mono", bold=True, family="ibm_plex_mono")
    body = get_font(16, role="mono", family="ibm_plex_mono")
    draw.text((28, 18), title, font=head, fill=POSTER_TEXT)
    draw.text((28, 60), description, font=body, fill=POSTER_MUTED)
    width = (1184-16*(columns-1))//columns
    for index, (label, resource) in enumerate(panels):
        x, y = 28+(index%columns)*(width+16), 100+(index//columns)*258
        draw.text((x, y), label, font=body, fill=POSTER_TEXT)
        with Image.open(BytesIO(resource.png)) as image:
            thumb = ImageOps.contain(image, (width, 224), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x, y+25))
    save_png_atomic(sheet, OUTPUT / "comparison" / name)


def _measure(action: Callable[[], T]) -> tuple[T, float]:
    start = perf_counter()
    result = action()
    return result, perf_counter()-start


def main() -> None:
    analyses = {}
    timings = {}
    for kind in ("grid", "curves"):
        reference = synthetic_reference(kind)
        _atomic_write_bytes(OUTPUT / "references" / f"{kind}.png", reference)
        analyses[kind], duration = _measure(lambda: analyze_reference(reference))
        timings[f"analysis_{kind}"] = {"seconds": duration, "bytes": len(reference)}
    grid, curves = analyses["grid"], analyses["curves"]

    base = CreativeSettings(theme="SYNAPSE", level="composition", influence=100)
    five = [(key, generate_resource(context_from_reference(grid, replace(base, theme=key)), "title"))
            for key in ART_DIRECTIONS]
    _sheet("five-temas.png", "FIVE DIRECTIONS / ONE REFERENCE", "Grid reference · Strict · 1920 × 1080", five)

    def frames(analysis, template, labels, configure):
        return [(str(label), generate_resource(context_from_reference(analysis, configure(template, label)), "title"))
                for label in labels]

    base = replace(base, theme="ELYSIUM")
    levels = frames(curves, base, ("palette", "style", "composition"), lambda config, x: replace(config, level=x))
    _sheet("niveles.png", "LEVELS / ELYSIUM", "Curves reference · Same palette · Influence 100", levels)
    influence = frames(curves, base, (0, 50, 100), lambda config, x: replace(config, influence=x))
    _sheet("influencia.png", "INFLUENCE / ELYSIUM", "Curves reference · Composition · Same palette", influence)
    seeds = frames(grid, replace(base, theme="SYNAPSE"), (42, 721),
                   lambda config, x: replace(config, seed=x, variation=True))
    _sheet("semillas.png", "SEEDS / SYNAPSE", "Grid reference · Composition · Influence 100", seeds)

    content = CreativeContent(game_name="Distrito de la memoria", universe_name="La ciudad sumergida",
        item_name="Relé del umbral", description="Una pieza de la red que conserva recuerdos perdidos",
        subtitle="La señal despierta", poster_title="Cartografía de la memoria", project_name="Cuaderno de arte")
    showcase = context_from_reference(grid, replace(base, theme="SYNAPSE", content=content))
    resources = {}
    for kind in ("title", "hud", "card", "loading", "components", "poster", "print"):
        resource, seconds = _measure(lambda: generate_resource(showcase, kind))
        _atomic_write_bytes(OUTPUT / "kit" / f"{kind}.png", resource.png)
        timings[kind] = {"seconds": seconds, "bytes": len(resource.png)}
        resources[kind] = resource.manifest
    kit, seconds = _measure(lambda: generate_kit(showcase))
    _atomic_write_bytes(OUTPUT / "kit" / "kit.zip", kit.zip_bytes)
    _json(OUTPUT / "kit" / "manifest.json", kit.manifest)
    _json(OUTPUT / "kit" / "credits.json", kit.credits)
    timings["kit_zip"] = {"seconds": seconds, "bytes": len(kit.zip_bytes)}
    editorial = generate_resource(context_from_reference(curves, base), "print")
    _atomic_write_bytes(OUTPUT / "editorial" / "elysium-a4.png", editorial.png)
    info = psutil.Process().memory_info()
    _json(OUTPUT / "validation" / "registros.json", {
        "reference_analysis": {key: {"sha256": value["sha256"], "dimensions": value["original_dimensions"],
                                     "visual": value["visual"]} for key, value in analyses.items()},
        "recommendations": {key: asdict(context_from_reference(value).recommendation)
                            for key, value in analyses.items()},
        "comparison_parameters": {key: {name: resource.manifest["render_parameters"] for name, resource in group}
                                  for key, group in (("themes", five), ("levels", levels),
                                                     ("influence", influence), ("seeds", seeds))},
        "timings_local": timings, "peak_working_set_bytes": getattr(info, "peak_wset", None),
        "resources": resources, "elysium_print": editorial.manifest,
    })
    print("10E.3: dos referencias sintéticas, cuatro láminas, kit completo y A4 editorial")


if __name__ == "__main__":
    main()
