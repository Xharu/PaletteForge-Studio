"""Generate A4 300 DPI editorial print posters, montage, and contrast report for the 3 approved works."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path

from PIL import Image, ImageDraw

from app.config import OUTPUTS_DIR
from app.print_poster import (
    PRINT_DPI,
    PRINT_SIZE,
    render_print_poster,
    save_png_atomic_dpi,
)
from app.render import StyleVariant, get_font, save_png_atomic
from app.repository import ArtworkRepository

CURATED_PRINT_SPECS: tuple[tuple[int, StyleVariant], ...] = (
    (112626, "NOCTURNE"),
    (141168, "ATLAS"),
    (135420, "ORBIT"),
)


def main() -> None:
    repo = ArtworkRepository.from_files()
    out_root = OUTPUTS_DIR / "opcionales"
    print_dir = out_root / "print"
    print_dir.mkdir(parents=True, exist_ok=True)

    rendered_paths: list[tuple[int, StyleVariant, Path]] = []
    contrast_rows: list[dict[str, object]] = []
    summary_items: list[dict[str, object]] = []

    for artwork_id, variant in CURATED_PRINT_SPECS:
        artwork = repo.get_artwork(artwork_id)
        palette = repo.get_palette(artwork_id)
        img_path = repo.get_cached_image_path(artwork_id)
        if artwork is None or palette is None or not img_path.exists():
            raise FileNotFoundError(
                f"Missing artwork, palette, or cached image for CMA {artwork_id}"
            )

        with Image.open(img_path) as src_img:
            poster_img, audit = render_print_poster(artwork, palette, src_img, variant=variant)

        dest = print_dir / f"{artwork_id}_{variant.lower()}_print.png"
        save_png_atomic_dpi(poster_img, dest, dpi=PRINT_DPI)
        rendered_paths.append((artwork_id, variant, dest))

        for entry in audit:
            row = asdict(entry)
            row["artwork_id"] = artwork_id
            row["variant"] = variant
            contrast_rows.append(row)

        min_ratio = min(e.ratio for e in audit)
        all_pass = all(e.passes_aa for e in audit)
        summary_items.append(
            {
                "artwork_id": artwork_id,
                "variant": variant,
                "title": artwork["title"],
                "dimensions": list(poster_img.size),
                "dpi": list(PRINT_DPI),
                "text_elements": len(audit),
                "min_contrast_ratio": min_ratio,
                "all_pass_aa": all_pass,
                "output_path": str(dest.as_posix()),
            }
        )

    # Write contrast report CSV
    report_csv = out_root / "print_contrast_report.csv"
    fieldnames = ["artwork_id", "variant", "element", "bg_hex", "fg_hex", "ratio", "passes_aa"]
    with report_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(contrast_rows)

    # Build 3-up visual montage (2100 x 1120)
    montage_w, montage_h = 2100, 1120
    montage = Image.new("RGB", (montage_w, montage_h), (16, 18, 20))
    draw = ImageDraw.Draw(montage)
    draw.text(
        (60, 36),
        "PALETTE FORGE STUDIO // PRINT STUDIO A4 300 DPI (2480x3508 PX)",
        font=get_font(26, role="mono", bold=True),
        fill=(229, 183, 124),
    )

    thumb_w = 600
    thumb_h = int(round(thumb_w * (PRINT_SIZE[1] / PRINT_SIZE[0])))  # ~849
    gap = 90
    start_x = (montage_w - (3 * thumb_w + 2 * gap)) // 2
    top_y = 104

    for idx, (artwork_id, variant, path) in enumerate(rendered_paths):
        x0 = start_x + idx * (thumb_w + gap)
        with Image.open(path) as p_img:
            dpi_info = p_img.info.get("dpi", PRINT_DPI)
            thumb = p_img.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        montage.paste(thumb, (x0, top_y))
        draw.rectangle((x0, top_y, x0 + thumb_w, top_y + thumb_h), outline=(53, 59, 67), width=2)
        draw.text(
            (x0, top_y + thumb_h + 18),
            f"CMA {artwork_id} · {variant} · {PRINT_SIZE[0]}x{PRINT_SIZE[1]} · {dpi_info[0]:.0f} DPI",
            font=get_font(18, role="mono", bold=True),
            fill=(241, 238, 232),
        )

    montage_path = out_root / "print_montage.png"
    save_png_atomic(montage, montage_path)

    summary_json = out_root / "print_summary.json"
    summary_json.write_text(
        json.dumps(
            {
                "posters": summary_items,
                "montage_path": str(montage_path.as_posix()),
                "contrast_report_csv": str(report_csv.as_posix()),
                "total_text_elements": len(contrast_rows),
                "min_contrast_ratio": min(r["ratio"] for r in contrast_rows),
                "all_pass_aa": all(r["passes_aa"] for r in contrast_rows),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Generated 3 A4 300 DPI print posters, montage ({montage_path}), and contrast report.")


if __name__ == "__main__":
    main()
