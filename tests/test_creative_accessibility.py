"""Tests for Phase 10C.1: Creative Accessibility, global WCAG filtering, and flexible mode."""

from __future__ import annotations

import io
import json
import zipfile

import pytest

from app.assets import (
    build_asset_kit_bundle,
    render_components_atlas,
    render_inventory_card,
    render_loading_screen,
)
from app.render import (
    PaletteContrastError,
    render_hud_screen,
    render_title_screen,
    resolve_functional_roles,
    verify_strict_palette_pixels,
)
from app.repository import ArtworkRepository
from studio.presentation import build_asset_filename, filter_artworks_catalog

INCOMPATIBLE_ARTWORK = {
    "id": 92844,
    "accession_number": "1958.47",
    "title": "Mid-tone Study",
    "artist": "Test Artist",
    "creation_date_earliest": 1880,
    "department": "Modern Art",
    "culture": "France",
    "share_license_status": "CC0",
}

INCOMPATIBLE_PALETTE = {
    "id": 92844,
    "palette": [
        {"hex": "#6E655F", "rgb": [110, 101, 95], "share": 0.35},
        {"hex": "#7D736B", "rgb": [125, 115, 107], "share": 0.25},
        {"hex": "#8B8077", "rgb": [139, 128, 119], "share": 0.20},
        {"hex": "#5C544E", "rgb": [92, 84, 78], "share": 0.12},
        {"hex": "#9B8F85", "rgb": [155, 143, 133], "share": 0.08},
    ],
    "roles": {"dark": "#5C544E", "light": "#9B8F85", "accent": "#8B8077"},
}

COMPATIBLE_PALETTE = {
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


def test_repository_precomputes_wcag_and_filters_before_pagination() -> None:
    repo = ArtworkRepository.from_files()
    all_items, total_all = repo.list_artworks(page=1, limit=50)
    comp_items, total_comp = repo.list_artworks(page=1, limit=20, accessibility="compatible")
    flex_items, total_flex = repo.list_artworks(page=1, limit=20, accessibility="flexible")

    assert total_all == 400
    assert total_comp == 240
    assert total_flex == 160
    assert total_comp + total_flex == total_all
    assert len(all_items) == 50
    assert all(item["wcag_accessible"] is True for item in comp_items)
    assert all(item["wcag_accessible"] is False for item in flex_items)

    # Known incompatible artwork CMA 92844
    art_92844 = repo.get_artwork(92844)
    assert art_92844 is not None
    assert art_92844["wcag_accessible"] is False
    assert art_92844["max_contrast_ratio"] < 4.5


def test_strict_mode_is_default_and_rejects_incompatible_palette() -> None:
    with pytest.raises(PaletteContrastError):
        resolve_functional_roles(INCOMPATIBLE_PALETTE["palette"], INCOMPATIBLE_PALETTE["roles"])
    with pytest.raises(PaletteContrastError):
        render_title_screen(INCOMPATIBLE_ARTWORK, INCOMPATIBLE_PALETTE)
    with pytest.raises(PaletteContrastError):
        render_inventory_card(INCOMPATIBLE_ARTWORK, INCOMPATIBLE_PALETTE)


def test_flexible_mode_renders_all_screens_and_kits_with_aa_contrast() -> None:
    for variant in ("NOCTURNE", "ATLAS", "ORBIT"):
        title_img, title_audit, title_roles = render_title_screen(
            INCOMPATIBLE_ARTWORK, INCOMPATIBLE_PALETTE, variant=variant, mode="flexible"
        )
        hud_img, hud_audit, _ = render_hud_screen(
            INCOMPATIBLE_ARTWORK, INCOMPATIBLE_PALETTE, variant=variant, mode="flexible"
        )
        assert title_img.size == (1920, 1080)
        assert hud_img.size == (1920, 1080)
        assert title_roles.generation_mode == "flexible"
        assert set(title_roles.auxiliary_colors).issubset({"#000000", "#FFFFFF"})
        assert len(title_roles.auxiliary_colors) >= 1
        assert all(e.passes_aa and e.ratio >= 4.5 for e in [*title_audit, *hud_audit])

        # Original 5 colors preserved on surfaces/ornaments
        orig_rgbs = {tuple(c["rgb"]) for c in INCOMPATIBLE_PALETTE["palette"]}
        assert title_roles.surface in orig_rgbs
        assert title_roles.primary in orig_rgbs

        allowed_extra = tuple(
            (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))
            for h in title_roles.auxiliary_colors
        )
        assert verify_strict_palette_pixels(title_img, INCOMPATIBLE_PALETTE["palette"], allowed_extra) == set()
        assert verify_strict_palette_pixels(hud_img, INCOMPATIBLE_PALETTE["palette"], allowed_extra) == set()


def test_flexible_asset_kit_bundle_manifest_and_zip() -> None:
    bundle = build_asset_kit_bundle(
        INCOMPATIBLE_ARTWORK,
        INCOMPATIBLE_PALETTE,
        variant="ORBIT",
        mode="flexible",
    )
    manifest = bundle["manifest"]
    assert manifest["generation_mode"] == "flexible"
    assert manifest["strict_five_colors"] is False
    assert manifest["palette_hex"] == [c["hex"] for c in INCOMPATIBLE_PALETTE["palette"]]
    assert set(manifest["auxiliary_colors"]).issubset({"#000000", "#FFFFFF"})
    assert manifest["contrast_summary"]["all_pass_4_5"] is True
    assert manifest["contrast_summary"]["min_ratio"] >= 4.5

    with zipfile.ZipFile(io.BytesIO(bundle["zip_bytes"]), "r") as zf:
        names = set(zf.namelist())
        assert names == {"card.png", "loading.png", "components.png", "manifest.json", "credits.json"}
        manifest_in_zip = json.loads(zf.read("manifest.json").decode("utf-8"))
        assert manifest_in_zip["generation_mode"] == "flexible"


def test_flexible_mode_on_compatible_palette_uses_no_auxiliary_colors() -> None:
    roles = resolve_functional_roles(
        COMPATIBLE_PALETTE["palette"],
        COMPATIBLE_PALETTE["roles"],
        mode="flexible",
    )
    assert roles.auxiliary_colors == ()


def test_frontend_global_filter_and_differentiated_filenames() -> None:
    catalog = [
        {"id": 1, "title": "Alpha", "artist": "A", "department": "Modern", "wcag_accessible": True},
        {"id": 2, "title": "Beta", "artist": "B", "department": "Modern", "wcag_accessible": False},
        {"id": 3, "title": "Gamma", "artist": "C", "department": "Asian", "wcag_accessible": False},
    ]
    assert len(filter_artworks_catalog(catalog, accessibility="compatible")) == 1
    assert len(filter_artworks_catalog(catalog, accessibility="flexible")) == 2
    assert len(filter_artworks_catalog(catalog, department="Modern", accessibility="flexible")) == 1

    assert build_asset_filename(92844, "NOCTURNE", "kit.zip", mode="strict") == "paletteforge_92844_nocturne_kit.zip"
    assert build_asset_filename(92844, "NOCTURNE", "kit.zip", mode="flexible") == "paletteforge_92844_nocturne_flexible_kit.zip"
