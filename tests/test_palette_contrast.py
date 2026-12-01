"""Unit tests for palette extraction, determinism, roles, 38 features, and WCAG contrast."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from app import contrast, palette
from scripts import extract


def _make_five_band_image() -> Image.Image:
    """Create a synthetic 80x100 RGB image with 5 distinct color bands."""
    arr = np.zeros((100, 80, 3), dtype=np.uint8)
    arr[0:35, :] = [15, 20, 30]       # 35% dark
    arr[35:60, :] = [240, 235, 225]   # 25% light
    arr[60:80, :] = [210, 40, 50]     # 20% saturated red
    arr[80:92, :] = [60, 120, 180]    # 12% medium blue
    arr[92:100, :] = [120, 115, 110]  # 8% muted gray
    return Image.fromarray(arr, mode="RGB")


def test_extract_palette_determinism_and_roles() -> None:
    """Verify deterministic K-means extraction, 38 finite features, and role assignment."""
    img = _make_five_band_image()
    res1 = palette.extract_palette_from_image(img)
    res2 = palette.extract_palette_from_image(img)

    assert res1 == res2
    assert len(res1["palette"]) == 5
    assert len(res1["features"]) == 38
    assert list(res1["features"].keys()) == list(palette.FEATURE_NAMES)
    assert all(np.isfinite(v) for v in res1["features"].values())

    shares = [c["share"] for c in res1["palette"]]
    assert shares == sorted(shares, reverse=True)
    assert sum(shares) == pytest.approx(1.0, abs=1e-6)

    assert res1["roles"]["dark"] == "#0F141E"
    assert res1["roles"]["light"] == "#F0EBE1"
    assert res1["roles"]["accent"] == "#D22832"


def test_feature_equivalence_between_extraction_and_api_payload() -> None:
    """Verify shuffled HEX/share payload yields identical 38 features as extraction."""
    img = _make_five_band_image()
    extracted = palette.extract_palette_from_image(img)

    # Reverse order of colors and shares as an API payload might send
    reversed_items = list(reversed(extracted["palette"]))
    hex_colors = [item["hex"] for item in reversed_items]
    shares = [item["share"] for item in reversed_items]

    api_features = palette.features_from_hex_payload(hex_colors, shares)
    for name in palette.FEATURE_NAMES:
        assert api_features[name] == pytest.approx(extracted["features"][name], abs=1e-5)


def test_canonicalize_tie_break_and_degenerate_rejection() -> None:
    """Verify RGB ascending tie-break and rejection of duplicate rounded centers."""
    colors = [(200, 100, 50), (100, 100, 50), (10, 20, 30), (40, 50, 60), (70, 80, 90)]
    shares = [0.2, 0.2, 0.2, 0.2, 0.2]
    sorted_colors, sorted_shares = palette.canonicalize_palette(colors, shares)
    assert sorted_colors[0] == (10, 20, 30)
    assert sum(sorted_shares) == pytest.approx(1.0)

    solid_img = Image.new("RGB", (80, 80), color=(100, 100, 100))
    with pytest.raises(palette.DegeneratePaletteError):
        palette.extract_palette_from_image(solid_img)


def test_wcag_contrast_black_white_and_incompatible_palette() -> None:
    """Verify WCAG contrast calculation for black/white, 4.5 threshold, and low-contrast palettes."""
    assert contrast.contrast_ratio((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0, abs=1e-4)
    assert contrast.contrast_ratio((128, 128, 128), (128, 128, 128)) == pytest.approx(1.0, abs=1e-4)

    low_contrast_palette = [
        {"hex": "#707070", "rgb": [112, 112, 112], "share": 0.2},
        {"hex": "#787878", "rgb": [120, 120, 120], "share": 0.2},
        {"hex": "#808080", "rgb": [128, 128, 128], "share": 0.2},
        {"hex": "#888888", "rgb": [136, 136, 136], "share": 0.2},
        {"hex": "#909090", "rgb": [144, 144, 144], "share": 0.2},
    ]
    eval_low = contrast.evaluate_palette_contrast(low_contrast_palette)
    assert eval_low["accessible"] is False
    assert eval_low["max_ratio"] < contrast.MIN_TEXT_CONTRAST


def test_extract_dataset_incremental_and_excludes_degenerate(tmp_path: Path) -> None:
    """Verify extract_dataset excludes degenerate images and skips unchanged reruns."""
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    _make_five_band_image().save(cache_dir / "1.jpg", format="JPEG")
    Image.new("RGB", (80, 80), color=(50, 50, 50)).save(cache_dir / "2.jpg", format="JPEG")

    artworks_csv = tmp_path / "artworks.csv"
    pd.DataFrame([{"id": 1}, {"id": 2}]).to_csv(artworks_csv, index=False)

    out_dir = tmp_path / "out"
    first = extract.extract_dataset(
        artworks_csv=artworks_csv,
        cache_dir=cache_dir,
        output_dir=out_dir,
    )
    assert first["valid_palettes"] == 1
    assert first["failures_count"] == 1
    assert first["skipped_cached_run"] is False

    second = extract.extract_dataset(
        artworks_csv=artworks_csv,
        cache_dir=cache_dir,
        output_dir=out_dir,
    )
    assert second["skipped_cached_run"] is True
