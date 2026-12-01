"""Unit and API tests for Creative Studio Game Asset Kit (Option 6)."""

from __future__ import annotations

import io
import json
import zipfile

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import assets, render
from app.main import app

SAMPLE_ARTWORK = {
    "id": 999999,
    "accession_number": "2026.1",
    "title": "Synthetic Specimen Artwork",
    "artist": "Test Artist",
    "creation_date_earliest": 1888,
    "department": "Modern European Painting and Sculpture",
    "culture": "French",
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
def test_asset_kit_dimensions_transparency_strict_colors_and_contrast(
    variant: render.StyleVariant,
) -> None:
    bundle = assets.build_asset_kit_bundle(SAMPLE_ARTWORK, SAMPLE_PALETTE, variant=variant)

    card = bundle["card_img"]
    assert card.size == (512, 768)
    assert card.mode == "RGBA"
    assert card.getpixel((0, 0))[3] == 0  # Real transparent outer margin
    assert render.verify_strict_palette_pixels(card, SAMPLE_PALETTE["palette"]) == set()

    loading = bundle["loading_img"]
    assert loading.size == (1920, 1080)
    assert loading.mode == "RGB"
    assert render.verify_strict_palette_pixels(loading, SAMPLE_PALETTE["palette"]) == set()

    atlas = bundle["atlas_img"]
    assert atlas.size == (1024, 1024)
    assert atlas.mode == "RGBA"
    assert atlas.getpixel((0, 0))[3] == 0  # Real transparent gutter
    assert render.verify_strict_palette_pixels(atlas, SAMPLE_PALETTE["palette"]) == set()

    assert bundle["manifest"]["contrast_summary"]["all_pass_4_5"] is True
    assert bundle["manifest"]["contrast_summary"]["min_ratio"] >= 4.5


def test_components_atlas_boxes_non_overlapping_and_separated_by_16px() -> None:
    _, _, _, components = assets.render_components_atlas(
        SAMPLE_ARTWORK, SAMPLE_PALETTE, variant="NOCTURNE"
    )
    assert len(components) >= 10
    for comp in components:
        assert comp["x"] >= 0 and comp["y"] >= 0
        assert comp["width"] > 0 and comp["height"] > 0
        assert comp["x"] + comp["width"] <= 1024
        assert comp["y"] + comp["height"] <= 1024

    for i, a in enumerate(components):
        ax0, ay0, ax1, ay1 = a["x"], a["y"], a["x"] + a["width"], a["y"] + a["height"]
        for b in components[i + 1 :]:
            bx0, by0, bx1, by1 = b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]
            gap_x = max(bx0 - ax1, ax0 - bx1)
            gap_y = max(by0 - ay1, ay0 - by1)
            assert max(gap_x, gap_y) >= 16, f"Insufficient separation between {a['name']} and {b['name']}"


def test_asset_kit_zip_is_deterministic_and_has_fixed_names() -> None:
    b1 = assets.build_asset_kit_bundle(SAMPLE_ARTWORK, SAMPLE_PALETTE, variant="ORBIT")
    b2 = assets.build_asset_kit_bundle(SAMPLE_ARTWORK, SAMPLE_PALETTE, variant="ORBIT")
    assert b1["zip_bytes"] == b2["zip_bytes"]

    with zipfile.ZipFile(io.BytesIO(b1["zip_bytes"]), "r") as zf:
        names = zf.namelist()
        assert names == ["card.png", "loading.png", "components.png", "manifest.json", "credits.json"]
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        credits = json.loads(zf.read("credits.json").decode("utf-8"))
        assert manifest["artwork_id"] == 999999
        assert credits["license"] == "CC0"
        assert credits["accession_number"] == "2026.1"


def test_api_asset_kit_endpoints_and_contrast() -> None:
    with TestClient(app) as client:
        for kind, expected_size in (
            ("card", (512, 768)),
            ("loading", (1920, 1080)),
            ("components", (1024, 1024)),
        ):
            r = client.get(f"/v1/artworks/112626/assets/{kind}.png?variant=NOCTURNE")
            assert r.status_code == 200
            assert r.headers["content-type"].startswith("image/png")
            img = Image.open(io.BytesIO(r.content))
            assert img.format == "PNG"
            assert img.size == expected_size

        r_zip = client.get("/v1/artworks/141168/assets.zip?variant=ATLAS")
        assert r_zip.status_code == 200
        assert r_zip.headers["content-type"].startswith("application/zip")
        with zipfile.ZipFile(io.BytesIO(r_zip.content), "r") as zf:
            assert set(zf.namelist()) == {
                "card.png",
                "loading.png",
                "components.png",
                "manifest.json",
                "credits.json",
            }

        r_contrast = client.get("/v1/artworks/135420/contrast")
        assert r_contrast.status_code == 200
        c_data = r_contrast.json()
        assert c_data["id"] == 135420
        assert c_data["accessible"] is True
        assert c_data["max_ratio"] >= 4.5
        assert len(c_data["pairs"]) == 20

        r_404 = client.get("/v1/artworks/999999999/assets/card.png")
        assert r_404.status_code == 404
        assert r_404.json()["error"]["code"] == "ARTWORK_NOT_FOUND"

        r_bad_kind = client.get("/v1/artworks/112626/assets/unknown.png")
        assert r_bad_kind.status_code == 422
        assert r_bad_kind.json()["error"]["code"] == "INVALID_INPUT"
