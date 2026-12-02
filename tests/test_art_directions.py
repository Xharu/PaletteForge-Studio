"""Compatibility and delivery checks for the internal five-theme renderer."""

from __future__ import annotations

import json
from io import BytesIO
from itertools import combinations
from typing import get_args
from zipfile import ZipFile

import pytest
from PIL import Image, ImageChops

from app.art_directions import ART_DIRECTIONS, StyleVariant
from app.assets import build_asset_kit_bundle
from app.contrast import contrast_ratio
from app.main import app
from app.palette import hex_to_rgb
from app.print_poster import image_to_png_bytes_dpi, render_print_poster
from app.render import (
    PaletteContrastError, render_basic_poster, render_hud_screen, render_title_screen,
    verify_strict_palette_pixels,
)
from app.repository import ArtworkRepository
from scripts.generate_art_directions import COMPARISON_ID, REPRESENTATIVES


@pytest.fixture(scope="module")
def repository() -> ArtworkRepository:
    return ArtworkRepository.from_files()


def _check_text(audit) -> None:
    assert audit
    assert all(
        row.passes_aa and contrast_ratio(hex_to_rgb(row.bg_hex), hex_to_rgb(row.fg_hex)) >= 4.5
        for row in audit
    )


def test_registry_and_public_api_keep_their_respective_contracts() -> None:
    original = ("NOCTURNE", "ATLAS", "ORBIT")
    assert get_args(StyleVariant) == original
    assert tuple(ART_DIRECTIONS) == (*original, "SYNAPSE", "ELYSIUM")
    assert len({style.composition for style in ART_DIRECTIONS.values()}) == 5
    assert len({style.motif for style in ART_DIRECTIONS.values()}) == 5
    paths = app.openapi()["paths"]
    for path in ("/v1/artworks/{artwork_id}/theme.png", "/v1/artworks/{artwork_id}/assets/{kind}.png",
                 "/v1/artworks/{artwork_id}/assets.zip", "/v1/artworks/{artwork_id}/print.png"):
        variant = next(param for param in paths[path]["get"]["parameters"] if param["name"] == "variant")
        assert variant["schema"]["enum"] == list(ART_DIRECTIONS)
        assert variant["schema"]["default"] == "NOCTURNE"


@pytest.mark.parametrize("renderer", [render_title_screen, render_hud_screen])
def test_five_compositions_keep_the_same_strict_palette(repository, renderer) -> None:
    artwork, palette = repository.get_artwork(COMPARISON_ID), repository.get_palette(COMPARISON_ID)
    screens = []
    for theme in ART_DIRECTIONS:
        image, audit, roles = renderer(artwork, palette, variant=theme)
        assert image.size == (1920, 1080) and image.mode == "RGB"
        assert not verify_strict_palette_pixels(image, palette["palette"])
        assert not roles.auxiliary_colors
        _check_text(audit)
        screens.append(image)

    for a, b in combinations(screens, 2):
        # Compare actual compositional pixels on a common coarse grid.
        delta = ImageChops.difference(a.resize((192, 108)), b.resize((192, 108)))
        changed = sum(pixel != (0, 0, 0) for pixel in delta.get_flattened_data())
        assert changed > 300


@pytest.mark.parametrize("theme,artwork_id", REPRESENTATIVES.items())
def test_new_kit_and_posters_preserve_formats_and_credits(repository, theme, artwork_id) -> None:
    artwork, palette = repository.get_artwork(artwork_id), repository.get_palette(artwork_id)
    for renderer in (render_title_screen, render_hud_screen):
        image, audit, _ = renderer(artwork, palette, variant=theme)
        assert not verify_strict_palette_pixels(image, palette["palette"])
        _check_text(audit)

    source = Image.new("RGB", (145, 87), (85, 78, 68))
    poster, poster_audit = render_basic_poster(artwork, palette, source, variant=theme)
    printed, print_audit = render_print_poster(artwork, palette, source, variant=theme)
    assert poster.size == (1240, 1754) and poster.mode == "RGB"
    _check_text(poster_audit)
    _check_text(print_audit)
    with Image.open(BytesIO(image_to_png_bytes_dpi(printed))) as decoded:
        assert decoded.format == "PNG" and decoded.size == (2480, 3508)
        assert decoded.info["dpi"] == pytest.approx((300, 300), abs=0.01)

    kit = build_asset_kit_bundle(artwork, palette, variant=theme)
    repeat = build_asset_kit_bundle(artwork, palette, variant=theme)
    assert kit["zip_bytes"] == repeat["zip_bytes"]
    with ZipFile(BytesIO(kit["zip_bytes"])) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == ["card.png", "loading.png", "components.png", "manifest.json", "credits.json"]
        for name, size, mode in [
            ("card.png", (512, 768), "RGBA"),
            ("loading.png", (1920, 1080), "RGB"),
            ("components.png", (1024, 1024), "RGBA"),
        ]:
            with Image.open(BytesIO(archive.read(name))) as image:
                assert (image.format, image.size, image.mode) == ("PNG", size, mode)
                if mode == "RGBA":
                    lo, hi = image.getchannel("A").getextrema()
                    assert (lo, hi) == (0, 255)
                    assert set(image.getchannel("A").histogram()[1:255]) == {0}
                assert not verify_strict_palette_pixels(image, palette["palette"])
        manifest = json.loads(archive.read("manifest.json"))
        credits = json.loads(archive.read("credits.json"))

    assert manifest["variant"] == theme and manifest["strict_five_colors"]
    assert manifest["auxiliary_colors"] == []
    assert manifest["palette_hex"] == [item["hex"] for item in palette["palette"]]
    assert manifest["contrast_summary"]["all_pass_4_5"]
    assert all(contrast_ratio(hex_to_rgb(row["bg_hex"]), hex_to_rgb(row["fg_hex"])) >= 4.5
               for row in manifest["contrast_audit"])
    assert credits["id"] == artwork_id and credits["license"] == "CC0"
    assert credits["accession_number"] == artwork["accession_number"]
    assert credits["artist"] == artwork["artist"]

    atlas = kit["atlas_img"].getchannel("A")
    painted = Image.new("L", atlas.size)
    entries = manifest["files"][2]["components"]
    assert len(entries) >= 10
    boxes = [(e["x"], e["y"], e["x"]+e["width"], e["y"]+e["height"]) for e in entries]
    for a, b in combinations(boxes, 2):
        assert max(b[0]-a[2], a[0]-b[2], b[1]-a[3], a[1]-b[3]) >= 16
    for box in boxes:
        painted.paste(atlas.crop(box), box)
        assert atlas.crop(box).getbbox()
    assert painted.tobytes() == atlas.tobytes()


@pytest.mark.parametrize("theme", REPRESENTATIVES)
def test_strict_rejection_and_flexible_text_fallback(repository, theme) -> None:
    artwork, palette = repository.get_artwork(122351), repository.get_palette(122351)
    assert not artwork["wcag_accessible"]
    with pytest.raises(PaletteContrastError):
        render_title_screen(artwork, palette, variant=theme)
    with pytest.raises(PaletteContrastError):
        build_asset_kit_bundle(artwork, palette, variant=theme)

    for renderer in (render_title_screen, render_hud_screen):
        image, audit, roles = renderer(artwork, palette, variant=theme, mode="flexible")
        _check_text(audit)
        assert roles.auxiliary_colors
        assert set(roles.auxiliary_colors) <= {"#000000", "#FFFFFF"}
        auxiliary = tuple(hex_to_rgb(color) for color in roles.auxiliary_colors)
        assert not verify_strict_palette_pixels(image, palette["palette"], allowed_extra_rgbs=auxiliary)
        assert all(roles.to_hex(getattr(roles, name)) not in roles.auxiliary_colors
                   for name in ("surface", "surface_alt", "primary", "ornament", "ornament_alt"))
    kit = build_asset_kit_bundle(artwork, palette, variant=theme, mode="flexible")
    manifest = kit["manifest"]
    assert manifest["generation_mode"] == "flexible" and not manifest["strict_five_colors"]
    assert manifest["auxiliary_colors"] and manifest["contrast_summary"]["all_pass_4_5"]
