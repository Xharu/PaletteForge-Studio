"""Generate 9 required gallery PNGs (3 artworks x poster/title/hud), montage, and contrast audit."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import pandas as pd
from PIL import Image, ImageDraw

from app.config import (
    ARTWORKS_CSV,
    CACHE_DIR,
    OUTPUTS_DIR,
    PALETTES_JSON,
    POSTERS_DIR,
    THEMES_DIR,
)
from app.render import (
    POSTER_BG,
    POSTER_BORDER,
    POSTER_CARD,
    POSTER_MUTED,
    POSTER_TEXT,
    StyleVariant,
    get_font,
    render_basic_poster,
    render_hud_screen,
    render_title_screen,
    save_png_atomic,
    verify_strict_palette_pixels,
)

DEFAULT_GALLERY_SELECTION: tuple[tuple[int, StyleVariant, str], ...] = (
    (
        112626,
        "NOCTURNE",
        "Baroque chiaroscuro (1715, European Painting & Sculpture): deep umber shadows and warm parchment highlights fit dark-fantasy framing.",
    ),
    (
        141168,
        "ATLAS",
        "Alpine realism (1877, Modern European Painting & Sculpture): glacial slate, pine greens, and misty cyan support cartographic exploration motifs.",
    ),
    (
        135420,
        "ORBIT",
        "Modernist abstraction (1926, American Painting & Sculpture): high-contrast silver-sage and obsidian curve match orbital telemetry geometry.",
    ),
)


def _build_montage(
    rows_images: list[tuple[int, StyleVariant, str, Image.Image, Image.Image, Image.Image]],
    dest_path: Path,
) -> None:
    """Create a 3x3 visual review montage (Poster, Title, HUD per artwork)."""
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
        "PALETTE FORGE STUDIO // GALLERY QUALITY GATE MONTAGE (9 OUTPUTS)",
        font=get_font(22, role="mono", bold=True),
        fill=POSTER_TEXT,
    )
    draw.text(
        (margin, margin + 34),
        "Columns: [1] Poster 1240x1754  |  [2] Strict 5-Color Title 1920x1080  |  [3] Strict 5-Color HUD 1920x1080",
        font=get_font(15, role="sans", bold=False),
        fill=POSTER_MUTED,
    )

    for row_idx, (art_id, variant, title, poster_img, title_img, hud_img) in enumerate(rows_images):
        top_y = margin + header_h + row_idx * (cell_h + row_label_h + gap)
        draw.text(
            (margin, top_y),
            f"CMA #{art_id}  //  {variant}  //  {title[:68]}",
            font=get_font(16, role="mono", bold=True),
            fill=POSTER_TEXT,
        )
        y_cards = top_y + row_label_h
        for col_idx, src_img in enumerate((poster_img, title_img, hud_img)):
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
            sheet.paste(thumb, (px, py))

    save_png_atomic(sheet, dest_path)


def generate_gallery(
    artworks_csv: Path = ARTWORKS_CSV,
    palettes_json: Path = PALETTES_JSON,
    cache_dir: Path = CACHE_DIR,
    posters_dir: Path = POSTERS_DIR,
    themes_dir: Path = THEMES_DIR,
    outputs_dir: Path = OUTPUTS_DIR,
    selection: tuple[tuple[int, StyleVariant, str], ...] = DEFAULT_GALLERY_SELECTION,
) -> dict[str, Any]:
    """Generate poster, title, and HUD PNGs for 3 distinct artworks plus montage and audit."""
    art_df = pd.read_csv(artworks_csv, encoding="utf-8").set_index("id")
    palettes_list = json.loads(palettes_json.read_text(encoding="utf-8"))
    palettes_map = {int(entry["id"]): entry for entry in palettes_list}

    audit_rows: list[dict[str, Any]] = []
    montage_inputs: list[tuple[int, StyleVariant, str, Image.Image, Image.Image, Image.Image]] = []
    generated_files: list[str] = []
    artwork_summaries: list[dict[str, Any]] = []

    for art_id, variant, rationale in selection:
        if art_id not in art_df.index or art_id not in palettes_map:
            raise KeyError(f"Selected artwork id={art_id} missing from artworks/palettes.")

        row = art_df.loc[art_id].to_dict()
        row["id"] = int(art_id)
        palette_entry = palettes_map[art_id]
        img_path = cache_dir / f"{art_id}.jpg"
        if not img_path.exists():
            raise FileNotFoundError(f"Missing cached image for gallery artwork {art_id}: {img_path}")

        with Image.open(img_path) as src_img:
            poster_img, poster_audit = render_basic_poster(row, palette_entry, src_img)

        title_img, title_audit, roles_title = render_title_screen(row, palette_entry, variant=variant)
        hud_img, hud_audit, _ = render_hud_screen(row, palette_entry, variant=variant)

        # Strict pixel check on title & HUD
        extra_title = verify_strict_palette_pixels(title_img, palette_entry["palette"])
        extra_hud = verify_strict_palette_pixels(hud_img, palette_entry["palette"])
        if extra_title or extra_hud:
            raise AssertionError(
                f"Strict pixel violation for {art_id}: title_extra={len(extra_title)}, hud_extra={len(extra_hud)}"
            )

        poster_path = posters_dir / f"{art_id}_poster.png"
        title_path = themes_dir / f"{art_id}_title.png"
        hud_path = themes_dir / f"{art_id}_hud.png"
        save_png_atomic(poster_img, poster_path)
        save_png_atomic(title_img, title_path)
        save_png_atomic(hud_img, hud_path)
        generated_files.extend([str(poster_path), str(title_path), str(hud_path)])

        for screen_name, entries in (("poster", poster_audit), ("title", title_audit), ("hud", hud_audit)):
            for entry in entries:
                audit_rows.append(
                    {
                        "artwork_id": art_id,
                        "variant": variant,
                        "screen": screen_name,
                        "element": entry.element,
                        "bg_hex": entry.bg_hex,
                        "fg_hex": entry.fg_hex,
                        "contrast_ratio": entry.ratio,
                        "passes_4_5": entry.passes_aa,
                    }
                )

        min_screen_ratio = min(e.ratio for e in (*title_audit, *hud_audit))
        min_poster_ratio = min(e.ratio for e in poster_audit)
        artwork_summaries.append(
            {
                "id": art_id,
                "variant": variant,
                "title": str(row["title"]),
                "department": str(row["department"]),
                "year": int(row["creation_date_earliest"]) if pd.notna(row["creation_date_earliest"]) else None,
                "rationale": rationale,
                "palette_hex": [c["hex"] for c in palette_entry["palette"]],
                "functional_roles": {
                    "surface": roles_title.to_hex(roles_title.surface),
                    "surface_alt": roles_title.to_hex(roles_title.surface_alt),
                    "primary": roles_title.to_hex(roles_title.primary),
                    "text_on_surface": roles_title.to_hex(roles_title.text_on_surface),
                    "text_on_primary": roles_title.to_hex(roles_title.text_on_primary),
                },
                "min_title_hud_contrast": round(min_screen_ratio, 4),
                "min_poster_contrast": round(min_poster_ratio, 4),
            }
        )
        montage_inputs.append((art_id, variant, str(row["title"]), poster_img, title_img, hud_img))

    montage_path = outputs_dir / "gallery_montage.png"
    _build_montage(montage_inputs, montage_path)

    audit_df = pd.DataFrame(audit_rows)
    contrast_csv_path = outputs_dir / "gallery_contrast_report.csv"
    tmp_csv = contrast_csv_path.with_suffix(".csv.tmp")
    audit_df.to_csv(tmp_csv, index=False, encoding="utf-8")
    os.replace(tmp_csv, contrast_csv_path)

    min_global = float(audit_df["contrast_ratio"].min())
    all_pass = bool(audit_df["passes_4_5"].all())

    summary = {
        "generated_png_count": len(generated_files),
        "generated_files": generated_files,
        "montage_path": str(montage_path),
        "contrast_report_csv": str(contrast_csv_path),
        "total_text_elements_audited": len(audit_df),
        "min_contrast_ratio": round(min_global, 4),
        "all_elements_pass_4_5": all_pass,
        "artworks": artwork_summaries,
    }
    summary_path = outputs_dir / "gallery_summary.json"
    tmp_json = summary_path.with_suffix(".json.tmp")
    tmp_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp_json, summary_path)
    return summary


def main() -> int:
    """CLI entry point for gallery generation."""
    parser = argparse.ArgumentParser(description="Generate 9 required PNGs + montage.")
    parser.parse_args()
    summary = generate_gallery()
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
