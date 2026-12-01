"""Tests for Pillow graphic engine: sizes, PNG format, strict palette pixels, and WCAG contrast."""

from __future__ import annotations

import io
import json

import pytest
from PIL import Image

from app import render
from app.config import OUTPUTS_DIR, POSTERS_DIR, THEMES_DIR
from scripts.generate_gallery import DEFAULT_GALLERY_SELECTION

SAMPLE_ARTWORK = {
    "id": 999999,
    "accession_number": "2026.1",
    "title": "Synthetic Specimen Artwork",
    "artist": "Test Artist",
    "creation_date_earliest": 1888,
    "department": "Modern European Painting and Sculpture",
    "share_license_status": "CC0",
}

SAMPLE_PALETTE = {
    "id": 999999,
    "palette": [
        {"hex": "#1B2028", "rgb": [27, 32, 40], "share": 0.35},
        {"hex": "#2E3846", "rgb": [46, 56, 70], "share": 0.25},
        {"hex": "#62748A", "rgb": [98, 116, 138], "share": 0.18},
        {"hex": "#A8BACD", "rgb": [168, 186, 205], "share": 0.12},
        {"hex": "#E6ECF2", "rgb": [230, 236, 242], "share": 0.10},
    ],
    "roles": {"dark": "#1B2028", "light": "#E6ECF2", "accent": "#62748A"},
}


@pytest.mark.parametrize("variant", ["NOCTURNE", "ATLAS", "ORBIT"])
def test_title_and_hud_strict_palette_dimensions_and_contrast(variant: render.StyleVariant) -> None:
    """Verify title/HUD are 1920x1080 PNGs using ONLY the 5 palette RGBs and >=4.5:1 contrast."""
    for screen_fn in (render.render_title_screen, render.render_hud_screen):
        img, audit, _ = screen_fn(SAMPLE_ARTWORK, SAMPLE_PALETTE, variant=variant)
        assert img.size == (1920, 1080)
        assert img.mode == "RGB"

        # Round-trip PNG bytes
        png_bytes = render.image_to_png_bytes(img)
        decoded = Image.open(io.BytesIO(png_bytes))
        assert decoded.format == "PNG"
        assert decoded.size == (1920, 1080)

        # Strict 5-color check: zero intermediate colors
        extra_colors = render.verify_strict_palette_pixels(decoded, SAMPLE_PALETTE["palette"])
        assert extra_colors == set()

        # Every text element must achieve >= 4.5:1
        assert len(audit) >= 5
        assert all(entry.passes_aa and entry.ratio >= 4.5 for entry in audit)


def test_poster_dimensions_and_contrast() -> None:
    """Verify basic poster renders at 1240x1754 PNG with >=4.5:1 text contrast."""
    src_img = Image.new("RGB", (400, 300), color=(90, 110, 130))
    poster_img, audit = render.render_basic_poster(SAMPLE_ARTWORK, SAMPLE_PALETTE, src_img)

    assert poster_img.size == (1240, 1754)
    png_bytes = render.image_to_png_bytes(poster_img)
    decoded = Image.open(io.BytesIO(png_bytes))
    assert decoded.format == "PNG"
    assert decoded.size == (1240, 1754)
    assert all(entry.passes_aa and entry.ratio >= 4.5 for entry in audit)


def test_incompatible_palette_raises_domain_error() -> None:
    """Verify palettes lacking any >=4.5:1 pair raise PaletteContrastError without altering colors."""
    low_contrast = [
        {"hex": "#707070", "rgb": [112, 112, 112], "share": 0.2},
        {"hex": "#767676", "rgb": [118, 118, 118], "share": 0.2},
        {"hex": "#7C7C7C", "rgb": [124, 124, 124], "share": 0.2},
        {"hex": "#828282", "rgb": [130, 130, 130], "share": 0.2},
        {"hex": "#888888", "rgb": [136, 136, 136], "share": 0.2},
    ]
    with pytest.raises(render.PaletteContrastError) as exc_info:
        render.render_title_screen(SAMPLE_ARTWORK, {"id": 1, "palette": low_contrast, "roles": {}})
    assert exc_info.value.max_ratio < 4.5


def test_generated_gallery_files_if_present() -> None:
    """Validate generated 9 gallery PNGs if generate_gallery has been executed."""
    summary_path = OUTPUTS_DIR / "gallery_summary.json"
    if not summary_path.exists():
        pytest.skip("Gallery outputs not generated yet.")

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["generated_png_count"] == 9
    assert summary["all_elements_pass_4_5"] is True
    assert summary["min_contrast_ratio"] >= 4.5

    for art_id, _, _ in DEFAULT_GALLERY_SELECTION:
        with Image.open(POSTERS_DIR / f"{art_id}_poster.png") as p_img:
            assert p_img.format == "PNG" and p_img.size == (1240, 1754)
        with Image.open(THEMES_DIR / f"{art_id}_title.png") as t_img:
            assert t_img.format == "PNG" and t_img.size == (1920, 1080)
        with Image.open(THEMES_DIR / f"{art_id}_hud.png") as h_img:
            assert h_img.format == "PNG" and h_img.size == (1920, 1080)
