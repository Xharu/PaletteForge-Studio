"""Generate Game Asset Kits (card, loading, components atlas, manifest, credits, ZIP) + montage for 3 artworks."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import pandas as pd
from PIL import Image, ImageDraw

from app.assets import build_asset_kit_bundle
from app.config import ARTWORKS_CSV, OUTPUTS_DIR, PALETTES_JSON
from app.render import (
    POSTER_BG,
    POSTER_BORDER,
    POSTER_CARD,
    POSTER_MUTED,
    POSTER_TEXT,
    StyleVariant,
    get_font,
    save_png_atomic,
)
from scripts.generate_gallery import DEFAULT_GALLERY_SELECTION


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _build_kits_montage(
    rows: list[tuple[int, StyleVariant, str, Image.Image, Image.Image, Image.Image]],
    dest_path: Path,
) -> None:
    """Create a 3x3 visual review montage (Card, Loading, Components Atlas) for the 3 artworks."""
    cell_w, cell_h = 560, 340
    margin = 36
    gap = 24
    header_h = 84
    row_label_h = 34
    total_w = margin * 2 + 3 * cell_w + 2 * gap
    total_h = margin * 2 + header_h + 3 * (cell_h + row_label_h) + 2 * gap

    sheet = Image.new("RGB", (total_w, total_h), POSTER_BG)
    draw = ImageDraw.Draw(sheet)

    draw.text(
        (margin, margin),
        "PALETTE FORGE STUDIO // CREATIVE STUDIO GAME ASSET KITS (3 ARTWORKS)",
        font=get_font(22, role="mono", bold=True),
        fill=POSTER_TEXT,
    )
    draw.text(
        (margin, margin + 34),
        "Columns: [1] Inventory Card 512x768 RGBA  |  [2] Loading 72% 1920x1080  |  [3] Component Atlas 1024x1024 RGBA",
        font=get_font(15, role="sans", bold=False),
        fill=POSTER_MUTED,
    )

    for row_idx, (art_id, variant, title, card_img, loading_img, atlas_img) in enumerate(rows):
        top_y = margin + header_h + row_idx * (cell_h + row_label_h + gap)
        draw.text(
            (margin, top_y),
            f"CMA #{art_id}  //  {variant}  //  {title[:68]}",
            font=get_font(16, role="mono", bold=True),
            fill=POSTER_TEXT,
        )
        y_cards = top_y + row_label_h
        for col_idx, src_img in enumerate((card_img, loading_img, atlas_img)):
            x_card = margin + col_idx * (cell_w + gap)
            draw.rectangle(
                (x_card, y_cards, x_card + cell_w, y_cards + cell_h),
                fill=POSTER_CARD,
                outline=POSTER_BORDER,
                width=2,
            )
            pad = 10
            scale = min((cell_w - 2 * pad) / src_img.width, (cell_h - 2 * pad) / src_img.height)
            nw = max(1, int(round(src_img.width * scale)))
            nh = max(1, int(round(src_img.height * scale)))
            thumb = src_img.resize((nw, nh), Image.Resampling.LANCZOS)
            px = x_card + (cell_w - nw) // 2
            py = y_cards + (cell_h - nh) // 2
            if thumb.mode == "RGBA":
                sheet.paste(thumb, (px, py), thumb)
            else:
                sheet.paste(thumb, (px, py))

    save_png_atomic(sheet, dest_path)


def generate_asset_kits(
    artworks_csv: Path = ARTWORKS_CSV,
    palettes_json: Path = PALETTES_JSON,
    outputs_dir: Path = OUTPUTS_DIR,
    selection: tuple[tuple[int, StyleVariant, str], ...] = DEFAULT_GALLERY_SELECTION,
) -> dict[str, Any]:
    """Generate and persist 3 Game Asset Kits + visual montage into outputs/opcionales/."""
    art_df = pd.read_csv(artworks_csv, encoding="utf-8").set_index("id")
    palettes_list = json.loads(palettes_json.read_text(encoding="utf-8"))
    palettes_map = {int(entry["id"]): entry for entry in palettes_list}

    opt_dir = outputs_dir / "opcionales"
    kits_dir = opt_dir / "kits"
    montage_rows: list[tuple[int, StyleVariant, str, Image.Image, Image.Image, Image.Image]] = []
    kit_summaries: list[dict[str, Any]] = []

    for art_id, variant, _rationale in selection:
        if art_id not in art_df.index or art_id not in palettes_map:
            raise KeyError(f"Selected artwork id={art_id} missing from artworks/palettes.")
        row = art_df.loc[art_id].to_dict()
        row["id"] = int(art_id)
        palette_entry = palettes_map[art_id]

        bundle = build_asset_kit_bundle(row, palette_entry, variant=variant)
        art_dir = kits_dir / str(art_id)
        _atomic_write_bytes(art_dir / "card.png", bundle["card_bytes"])
        _atomic_write_bytes(art_dir / "loading.png", bundle["loading_bytes"])
        _atomic_write_bytes(art_dir / "components.png", bundle["atlas_bytes"])
        _atomic_write_bytes(
            art_dir / "manifest.json",
            json.dumps(bundle["manifest"], indent=2, ensure_ascii=False).encode("utf-8"),
        )
        _atomic_write_bytes(
            art_dir / "credits.json",
            json.dumps(bundle["credits"], indent=2, ensure_ascii=False).encode("utf-8"),
        )
        zip_name = f"paletteforge_{art_id}_{variant.lower()}_kit.zip"
        _atomic_write_bytes(art_dir / zip_name, bundle["zip_bytes"])

        montage_rows.append(
            (art_id, variant, str(row["title"]), bundle["card_img"], bundle["loading_img"], bundle["atlas_img"])
        )
        kit_summaries.append(
            {
                "artwork_id": art_id,
                "variant": variant,
                "dir": str(art_dir),
                "zip_path": str(art_dir / zip_name),
                "zip_size_bytes": len(bundle["zip_bytes"]),
                "contrast_summary": bundle["manifest"]["contrast_summary"],
                "atlas_components_count": len(bundle["manifest"]["files"][2]["components"]),
            }
        )

    montage_path = opt_dir / "asset_kits_montage.png"
    _build_kits_montage(montage_rows, montage_path)

    summary = {
        "kits_generated": len(kit_summaries),
        "montage_path": str(montage_path),
        "kits": kit_summaries,
    }
    summary_path = opt_dir / "asset_kits_summary.json"
    _atomic_write_bytes(summary_path, json.dumps(summary, indent=2, ensure_ascii=False).encode("utf-8"))
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate 3 Creative Studio Game Asset Kits + montage.")
    parser.parse_args()
    summary = generate_asset_kits()
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
