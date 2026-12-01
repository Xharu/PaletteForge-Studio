"""Unit tests for Print Studio A4 300 DPI editorial posters."""

from __future__ import annotations

import io

import numpy as np
import pytest
from PIL import Image

from app.print_poster import (
    PRINT_DPI,
    PRINT_SIZE,
    image_to_png_bytes_dpi,
    render_print_poster,
)

SAMPLE_ARTWORK = {
    "id": 112626,
    "accession_number": "1969.279",
    "title": "The Supper at Emmaus",
    "artist": "Bartolomeo Cavarozzi (Italian, c. 1590-1625)",
    "creation_date_earliest": 1615,
    "department": "European Painting and Sculpture",
    "culture": "Italy, Rome",
    "share_license_status": "CC0",
}

SAMPLE_PALETTE = {
    "id": 112626,
    "palette": [
        {"hex": "#1B1612", "rgb": [27, 22, 18], "share": 0.42},
        {"hex": "#4A3525", "rgb": [74, 53, 37], "share": 0.24},
        {"hex": "#8C6843", "rgb": [140, 104, 67], "share": 0.16},
        {"hex": "#C9A576", "rgb": [201, 165, 118], "share": 0.11},
        {"hex": "#EFE2CC", "rgb": [239, 226, 204], "share": 0.07},
    ],
    "roles": {"dark": "#1B1612", "light": "#EFE2CC", "accent": "#8C6843"},
}


@pytest.mark.parametrize("variant", ["NOCTURNE", "ATLAS", "ORBIT"])
def test_print_poster_dimensions_dpi_and_contrast(variant: str) -> None:
    src = Image.new("RGB", (1200, 900), (110, 82, 54))
    img, audit = render_print_poster(SAMPLE_ARTWORK, SAMPLE_PALETTE, src, variant=variant)

    assert img.size == PRINT_SIZE
    assert img.mode == "RGB"
    assert len(audit) >= 12
    assert all(entry.passes_aa and entry.ratio >= 4.5 for entry in audit)

    # Verify CC0 credit element is audited
    elements = {entry.element for entry in audit}
    assert any("credit" in el or "license" in el for el in elements)

    # Verify PNG pHYs DPI metadata round-trip
    png_bytes = image_to_png_bytes_dpi(img, PRINT_DPI)
    with Image.open(io.BytesIO(png_bytes)) as decoded:
        assert decoded.size == PRINT_SIZE
        dpi_x, dpi_y = decoded.info.get("dpi", (0, 0))
        assert abs(dpi_x - 300.0) < 1.0
        assert abs(dpi_y - 300.0) < 1.0


def test_print_poster_variants_are_visually_distinct() -> None:
    src = Image.new("RGB", (1000, 1000), (90, 70, 55))
    img_n, _ = render_print_poster(SAMPLE_ARTWORK, SAMPLE_PALETTE, src, variant="NOCTURNE")
    img_a, _ = render_print_poster(SAMPLE_ARTWORK, SAMPLE_PALETTE, src, variant="ATLAS")
    img_o, _ = render_print_poster(SAMPLE_ARTWORK, SAMPLE_PALETTE, src, variant="ORBIT")

    arr_n = np.asarray(img_n.resize((248, 351)))
    arr_a = np.asarray(img_a.resize((248, 351)))
    arr_o = np.asarray(img_o.resize((248, 351)))

    assert float(np.mean(np.abs(arr_n.astype(float) - arr_a.astype(float)))) > 25.0
    assert float(np.mean(np.abs(arr_n.astype(float) - arr_o.astype(float)))) > 5.0


def test_print_poster_preserves_aspect_ratio_without_cropping() -> None:
    # Distinct solid artwork color to locate pasted rectangle inside frame
    art_color = (12, 180, 95)
    wide_src = Image.new("RGB", (1600, 400), art_color)
    img, _ = render_print_poster(SAMPLE_ARTWORK, SAMPLE_PALETTE, wide_src, variant="ATLAS")
    arr = np.asarray(img)
    mask = np.all(np.abs(arr.astype(int) - np.array(art_color)) <= 2, axis=-1)
    ys, xs = np.where(mask)
    assert len(xs) > 0 and len(ys) > 0
    rendered_w = int(xs.max() - xs.min() + 1)
    rendered_h = int(ys.max() - ys.min() + 1)
    rendered_ratio = rendered_w / rendered_h
    assert abs(rendered_ratio - 4.0) < 0.08
