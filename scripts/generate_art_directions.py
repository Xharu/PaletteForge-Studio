"""Render the two 10E.2 collections and five-theme comparisons from local CC0 data."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageOps

from app.art_directions import ART_DIRECTIONS, NewDirectionKey
from app.assets import build_asset_kit_bundle
from app.config import ARTWORKS_CSV, OUTPUTS_DIR
from app.print_poster import render_print_poster, save_png_atomic_dpi
from app.render import (
    POSTER_BG, POSTER_MUTED, POSTER_TEXT, ContrastEntry, get_font, render_basic_poster,
    render_hud_screen, render_title_screen, save_png_atomic, verify_strict_palette_pixels,
)
from app.repository import ArtworkRepository
from scripts.generate_asset_kits import _atomic_write_bytes

EVIDENCE_DIR = OUTPUTS_DIR / "reference_studio" / "10E.2"
REPRESENTATIVES: dict[NewDirectionKey, int] = {"SYNAPSE": 149112, "ELYSIUM": 106088}
COMPARISON_ID = 141168


def _json(path: Path, data: Any) -> None:
    _atomic_write_bytes(path, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def _catalogue_entry(repo: ArtworkRepository, artwork_id: int) -> tuple[dict[str, Any], dict[str, Any]]:
    artwork, palette = repo.get_artwork(artwork_id), repo.get_palette(artwork_id)
    if not artwork or not palette or artwork["license"] != "CC0" or not artwork["wcag_accessible"]:
        raise ValueError(f"CMA {artwork_id} must exist and support a Strict CC0 rendition")
    return artwork, palette


def _audit(audit: list[ContrastEntry]) -> dict[str, Any]:
    if not audit or any(not entry.passes_aa for entry in audit):
        raise ValueError("A rendered text pair failed the required contrast")
    return {"min_ratio": min(entry.ratio for entry in audit),
            "pairs": [asdict(entry) for entry in audit]}


def _write_collection(repo: ArtworkRepository, directory: Path, key: NewDirectionKey,
                      artwork_id: int, image_url: str) -> dict[str, Any]:
    artwork, palette = _catalogue_entry(repo, artwork_id)
    directory.mkdir(parents=True, exist_ok=True)
    title, title_audit, _ = render_title_screen(artwork, palette, variant=key)
    hud, hud_audit, _ = render_hud_screen(artwork, palette, variant=key)
    for name, image in (("title", title), ("hud", hud)):
        if verify_strict_palette_pixels(image, palette["palette"]):
            raise ValueError(f"Extra colors in {key} {name}")
        save_png_atomic(image, directory / f"{name}.png")
    with Image.open(repo.get_cached_image_path(artwork_id)) as source:
        poster, poster_audit = render_basic_poster(artwork, palette, source, variant=key)
        print_image, print_audit = render_print_poster(artwork, palette, source, variant=key)
    save_png_atomic(poster, directory / "poster.png")
    save_png_atomic_dpi(print_image, directory / "print-a4.png")
    kit = build_asset_kit_bundle(artwork, palette, variant=key)
    for name, payload in (("card.png", kit["card_bytes"]), ("loading.png", kit["loading_bytes"]),
                          ("components.png", kit["atlas_bytes"]), ("kit.zip", kit["zip_bytes"])):
        _atomic_write_bytes(directory / name, payload)
    _json(directory / "manifest.json", kit["manifest"])
    _json(directory / "credits.json", kit["credits"])

    inspected = {}
    for name in ("title", "hud", "card", "loading", "components", "poster", "print-a4"):
        with Image.open(directory / f"{name}.png") as image:
            image.load()
            inspected[name] = {"size": image.size, "mode": image.mode, "format": image.format,
                               "dpi": image.info.get("dpi")}
            if image.mode == "RGBA":
                inspected[name]["alpha_extrema"] = image.getchannel("A").getextrema()
    return {
        "credits": kit["credits"], "source_url": image_url, "palette": palette["palette"],
        "roles": palette["roles"], "max_palette_contrast": artwork["max_contrast_ratio"],
        "files": inspected, "title": _audit(title_audit), "hud": _audit(hud_audit),
        "poster": _audit(poster_audit), "print": _audit(print_audit),
        "kit_contrast": kit["manifest"]["contrast_summary"],
    }


def _write_comparison(directory: Path, artwork: dict[str, Any], palette: dict[str, Any],
                      kind: str) -> dict[str, Any]:
    renderer = render_title_screen if kind == "title" else render_hud_screen
    width, height = 520, 293
    sheet = Image.new("RGB", (1680, 812), POSTER_BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((40, 24), f"PALETTE FORGE STUDIO   /   FIVE {'TITLE SCREENS' if kind == 'title' else 'HUDS'}",
              font=get_font(26, role="mono", bold=True, family="ibm_plex_mono"), fill=POSTER_TEXT)
    draw.text((40, 67), f"ONE PALETTE   /   CMA {artwork['id']}   /   STRICT   /   1920 × 1080",
              font=get_font(18, role="mono", family="ibm_plex_mono"), fill=POSTER_MUTED)
    for i, swatch in enumerate(palette["palette"]):
        draw.rectangle((1220+i*82, 30, 1293+i*82, 62), fill=swatch["hex"])
        draw.text((1220+i*82, 66), swatch["hex"], font=get_font(13, role="mono"), fill=POSTER_TEXT)
    audit = {}
    for index, key in enumerate(ART_DIRECTIONS):
        image, pairs, _ = renderer(artwork, palette, variant=key)
        if verify_strict_palette_pixels(image, palette["palette"]):
            raise ValueError(f"Extra colors in comparison {kind} / {key}")
        save_png_atomic(image, directory / f"{kind}-{key.lower()}.png")
        x = (40, 580, 1120, 310, 850)[index]
        y = 109 + (index // 3) * 350
        draw.text((x, y), f"{index+1:02d} / {key}", font=get_font(20, role="mono", bold=True),
                  fill=POSTER_TEXT)
        sheet.paste(ImageOps.contain(image, (width, height), Image.Resampling.LANCZOS), (x, y+33))
        audit[key] = _audit(pairs)
    save_png_atomic(sheet, directory / f"{kind}-five-directions.png")
    return audit


def main() -> None:
    repo = ArtworkRepository.from_files()
    with ARTWORKS_CSV.open(encoding="utf-8", newline="") as source:
        image_urls = {int(row["id"]): row["image_url"] for row in csv.DictReader(source)
                      if int(row["id"]) in REPRESENTATIVES.values()}
    collections = {
        key: _write_collection(repo, EVIDENCE_DIR / key.lower(), key, artwork_id, image_urls[artwork_id])
        for key, artwork_id in REPRESENTATIVES.items()
    }
    artwork, palette = _catalogue_entry(repo, COMPARISON_ID)
    comparison = EVIDENCE_DIR / "comparison"
    comparison.mkdir(parents=True, exist_ok=True)
    _json(EVIDENCE_DIR / "validation" / "audit.json", {
        "collections": collections,
        "comparison": {"artwork_id": COMPARISON_ID, "palette": palette["palette"], "mode": "strict",
                       "title": _write_comparison(comparison, artwork, palette, "title"),
                       "hud": _write_comparison(comparison, artwork, palette, "hud")},
    })
    print("10E.2: 2 collections and 2 common-palette comparison sheets rendered")


if __name__ == "__main__":
    main()
