"""Behaviour, privacy, and historical compatibility of the guided engine."""

from __future__ import annotations

from dataclasses import replace
from io import BytesIO
import json
from zipfile import ZipFile

import pytest
from PIL import Image, ImageChops

from app import assets, direction_render, render
from app.art_directions import ART_DIRECTIONS
from app.generation_context import context_from_catalogue, context_from_reference, recommend_theme
from app.guidance import CreativeContent, CreativeSettings, VisualSignals
from app.palette import FEATURE_NAMES
from app.reference_analysis import analyze_reference
from app.reference_generation import generate_kit, generate_resource
from app.repository import ArtworkRepository
from scripts.generate_guided_evidence import synthetic_reference


@pytest.fixture(scope="module")
def analysis():
    return analyze_reference(synthetic_reference("grid"))


@pytest.fixture(scope="module")
def curves():
    return analyze_reference(synthetic_reference("curves"))


@pytest.fixture(scope="module")
def repository():
    return ArtworkRepository.from_files()


def _pixels_changed(first: bytes, second: bytes) -> int:
    with Image.open(BytesIO(first)) as a, Image.open(BytesIO(second)) as b:
        delta = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
        red, green, blue = delta.split()
        changed = ImageChops.lighter(ImageChops.lighter(red, green), blue)
        return changed.width*changed.height - changed.histogram()[0]


def test_sources_are_isolated_and_keep_real_identifiers(analysis, curves, repository) -> None:
    a = context_from_reference(analysis, author="Equipo de arte")
    b = context_from_reference(curves)
    canvas = context_from_catalogue(repository, 141168)
    assert a.source_type == "reference" and a.cma_id is None and a.credits["license"] is None
    assert a.reference_hash == analysis["sha256"] != b.reference_hash
    assert b.credits["artist"] is None and a.credits["artist"] == "Equipo de arte"
    assert canvas.source_type == "catalogue" and canvas.cma_id == 141168
    assert canvas.credits["license"] == "CC0" and canvas.reference_hash
    assert list(a.features) == list(canvas.features) == list(FEATURE_NAMES)
    raw = a.palette_entry()
    raw["palette"][0]["rgb"][0] = 0
    raw["roles"]["light"] = "test"
    assert a.palette_entry()["palette"] == analysis["palette"]
    assert a.palette_entry()["roles"]["light"] == analysis["roles"]["light"]
    with pytest.raises(ValueError, match="obra|identificador|Obra"):
        context_from_catalogue(repository, -1)


def test_auto_produces_five_ranked_explanations_and_manual_override(analysis) -> None:
    automatic = context_from_reference(analysis)
    manual = context_from_reference(analysis, CreativeSettings(theme="ATLAS"))
    recommendation = automatic.recommendation
    assert automatic.theme == recommendation.recommended
    assert len(recommendation.ranking) == 5
    assert set(r.theme for r in recommendation.ranking) == set(ART_DIRECTIONS)
    assert tuple(r.theme for r in recommendation.ranking[1:]) == recommendation.alternatives
    scores = [r.score for r in recommendation.ranking]
    assert scores == sorted(scores, reverse=True)
    for ranking in recommendation.ranking:
        assert ranking.score == pytest.approx(sum(value*weight for _, value, weight in ranking.factors))
        assert 0 <= ranking.score <= 1
    assert manual.theme == "ATLAS" and manual.recommendation == recommendation
    assert "HEURISTIC_AFFINITIES" in recommendation.warnings
    unavailable = recommend_theme(VisualSignals())
    assert unavailable.recommended == "NOCTURNE"
    assert all(r.score == .5 and not r.factors for r in unavailable.ranking)


@pytest.mark.parametrize("settings", [
    {"influence": -1}, {"influence": 101}, {"influence": float("nan")}, {"influence": True},
    {"seed": -1}, {"seed": True}, {"seed": 2**32}, {"variation": "on"},
    {"theme": "invalid"}, {"theme": []}, {"mode": "auto"}, {"level": "unknown"},
])
def test_invalid_settings_are_rejected(settings) -> None:
    with pytest.raises(ValueError):
        CreativeSettings(**settings)


@pytest.mark.parametrize("value", ["  ", "x"*41, "https://sample.test/", "..", "C:\\secret", "a\nb", "a\x00b", "<script>"])
def test_invalid_content_is_rejected(value) -> None:
    with pytest.raises(ValueError):
        CreativeContent(game_name=value)


@pytest.mark.parametrize("theme", ART_DIRECTIONS)
def test_all_five_can_render_the_seven_guided_formats(analysis, theme) -> None:
    context = context_from_reference(analysis, CreativeSettings(
        theme=theme, level="composition", influence=100, variation=True))
    expectations = {
        "title": ((1920, 1080), "RGB"), "hud": ((1920, 1080), "RGB"),
        "card": ((512, 768), "RGBA"), "loading": ((1920, 1080), "RGB"),
        "components": ((1024, 1024), "RGBA"), "poster": ((1240, 1754), "RGB"),
        "print": ((2480, 3508), "RGB"),
    }
    for kind, (size, mode) in expectations.items():
        result = generate_resource(context, kind)
        assert result.manifest["variant"] == theme
        assert result.manifest["palette"] == analysis["palette"]
        assert result.manifest["auxiliary_colors"] == []
        assert result.manifest["contrast_summary"]["min_ratio"] >= 4.5
        with Image.open(BytesIO(result.png)) as image:
            assert (image.format, image.size, image.mode) == ("PNG", size, mode)
            if mode == "RGBA":
                alpha = image.getchannel("A")
                assert alpha.getextrema() == (0, 255)
                assert not any(alpha.histogram()[1:255])
            if kind == "print":
                assert image.info["dpi"] == pytest.approx((300, 300), abs=.01)


@pytest.mark.parametrize("theme", ART_DIRECTIONS)
def test_varying_levels_and_influence_changes_geometry_not_color(curves, theme) -> None:
    settings = CreativeSettings(theme=theme, level="composition")
    contexts = [context_from_reference(curves, replace(settings, influence=amount))
                for amount in (0, 50, 100)]
    palette = context_from_reference(curves, replace(settings, level="palette", influence=100))
    style = context_from_reference(curves, replace(settings, level="style", influence=100))
    a, b, c = contexts
    assert a.guide == palette.guide
    assert b.guide.horizontal_bias == pytest.approx(c.guide.horizontal_bias/2)
    assert style.guide.horizontal_bias == style.guide.vertical_bias == 0
    assert 1 == a.guide.scale > b.guide.scale > c.guide.scale
    pngs = [generate_resource(context, "title").png for context in (a, b, c, style)]
    assert _pixels_changed(pngs[0], pngs[1]) > 100
    assert _pixels_changed(pngs[1], pngs[2]) > 100
    assert _pixels_changed(pngs[3], pngs[2]) > 100
    assert a.swatches == b.swatches == c.swatches == style.swatches
    historic = render.render_title_screen({}, a.palette_entry(), variant=theme)[0]
    assert pngs[0] == render.image_to_png_bytes(historic)


def test_variations_and_content_are_deterministic(analysis) -> None:
    base = CreativeSettings(theme="SYNAPSE", level="composition", influence=72, variation=True)
    a = context_from_reference(analysis, base)
    b = context_from_reference(analysis, replace(base, seed=345))
    assert a.swatches == b.swatches
    assert generate_kit(a).zip_bytes == generate_kit(a).zip_bytes
    assert _pixels_changed(generate_resource(a, "hud").png, generate_resource(b, "hud").png) > 100
    custom = CreativeContent(game_name=" El jardín de los caminos divididos ", universe_name="Bajo la ciudad",
        subtitle="La señal regresa", item_name="Prisma de los recuerdos", description="Un recuerdo que guarda la luz",
        project_name="Cuaderno de arte", poster_title="Cartografía de la memoria")
    name = context_from_reference(analysis, replace(base, content=custom))
    for kind in ("title", "card", "loading", "poster"):
        assert generate_resource(name, kind).png != generate_resource(a, kind).png
    assert name.settings.content.game_name == "El jardín de los caminos divididos"


@pytest.mark.parametrize("kind", ["hud", "card", "loading", "components", "poster", "print"])
def test_guided_geometry_reaches_the_other_resource_types(analysis, kind) -> None:
    settings = CreativeSettings(theme="SYNAPSE", level="composition")
    base = generate_resource(context_from_reference(analysis, settings), kind)
    guided = generate_resource(context_from_reference(analysis, replace(settings, influence=100)), kind)
    assert _pixels_changed(base.png, guided.png) > 100
    assert base.manifest["palette"] == guided.manifest["palette"]
    if kind == "components":
        for entry in guided.manifest["files"][0]["components"]:
            assert 0 <= entry["x"] < entry["x"]+entry["width"] <= 1024
            assert 0 <= entry["y"] < entry["y"]+entry["height"] <= 1024


def test_kit_fixed_members_and_explicit_source_binding(analysis, curves) -> None:
    context = context_from_reference(analysis, CreativeSettings(theme="ELYSIUM"))
    kit = generate_kit(context)
    with ZipFile(BytesIO(kit.zip_bytes)) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == ["card.png", "loading.png", "components.png", "manifest.json", "credits.json"]
        metadata = json.loads(archive.read("manifest.json"))
        assert metadata == kit.manifest
        assert "artwork_id" not in metadata
        assert not metadata["original_included"]
        assert metadata["reference_hash"] == analysis["sha256"]
        assert metadata["credits"]["license"] is None
    original = synthetic_reference("grid")
    no_image = generate_resource(context, "print")
    assert no_image.manifest["original_treatment"] is None
    with pytest.raises(ValueError, match="explícitamente"):
        generate_resource(context, "print", original_bytes=original)
    with pytest.raises(ValueError, match="SHA-256"):
        generate_resource(context_from_reference(curves), "print", include_original=True, original_bytes=original)
    included = generate_resource(context, "print", include_original=True, original_bytes=original)
    assert included.manifest["original_treatment"] == "quantized_to_palette"
    assert _pixels_changed(no_image.png, included.png) > 100


def test_incompatible_palette_rejected_in_strict_and_auxiliary_is_text_only(repository, monkeypatch) -> None:
    settings = CreativeSettings(theme="NOCTURNE", level="composition", influence=94)
    strict = context_from_catalogue(repository, 122351, settings)
    with pytest.raises(render.PaletteContrastError):
        generate_resource(strict, "title")
    flexible = context_from_catalogue(repository, 122351, replace(settings, mode="flexible"))
    kit = generate_kit(flexible)
    assert kit.manifest["auxiliary_colors"] == ["#FFFFFF"]
    assert kit.manifest["contrast_summary"]["min_ratio"] >= 4.5

    # Remove only the text pass. No auxiliary may remain in any decorative pixels.
    for module in (render, assets, direction_render):
        monkeypatch.setattr(module, "draw_text_binary", lambda *args, **kwargs: None)
    palette = flexible.palette_entry()
    for method in (render.render_title_screen, render.render_hud_screen, assets.render_inventory_card,
                   assets.render_loading_screen, assets.render_components_atlas):
        result = method({}, palette, variant=flexible.theme, mode="flexible", guide=flexible.guide)
        assert not render.verify_strict_palette_pixels(result[0], palette["palette"])
