"""Controlled regressions for the adaptive reference engine."""

from dataclasses import replace
from hashlib import sha256

import numpy as np
from PIL import Image, ImageDraw
import pytest

from app.art_directions import ART_DIRECTIONS
from app.composition import STRATEGIES
from app.generation_context import context_from_reference, recommend_theme
from app.reference_descriptors import structural_profile
from app.render import SCREEN_SIZE, draw_scene_background, resolve_render_roles
from app.guidance import CreativeSettings, VisualSignals, make_guide
from app.reference_analysis import analyze_reference
from app.reference_generation import generate_resource
from scripts.generate_guided_evidence import synthetic_reference


@pytest.mark.parametrize(("end", "orientation"), [
    ((140, 20), "horizontal"), ((20, 140), "vertical"),
    ((140, 140), "descending"), ((140, 140), "ascending"),
])
def test_sobel_classifies_edge_tangents(end, orientation):
    image = Image.new("L", (160, 160))
    origin = (20, 140) if orientation == "ascending" else (20, 20)
    if orientation == "ascending":
        end = (140, 20)
    ImageDraw.Draw(image).line((origin, end), fill=255, width=6)
    profile = structural_profile(np.asarray(image) / 255, np.ones((160, 160), dtype=bool))
    assert profile["orientation"] == orientation
    if orientation in ("ascending", "descending"):
        assert profile["axial_fraction"] < .2


def test_flat_and_mixed_orientation_and_mass():
    visible = np.ones((160, 160), dtype=bool)
    flat = structural_profile(np.zeros((160, 160)), visible)
    assert flat["orientation"] is None and flat["mass_center"] is None
    shape = np.zeros((160, 160))
    shape[30:68, 84:122] = 1
    right = structural_profile(shape, visible)
    left = structural_profile(shape[:, ::-1], visible)
    assert right["orientation"] == "mixed"
    assert left["mass_center"]["x"] < .4 < .6 < right["mass_center"]["x"]
    assert right["top_activity"] > .95


def test_repeated_grid_has_two_periods():
    y, x = np.mgrid[:160, :160]
    repeat = (((x % 16) < 4) | ((y % 16) < 4)).astype(float)
    profile = structural_profile(repeat, np.ones_like(repeat, dtype=bool))
    assert profile["modularity"] > .55
    assert profile["period_x_px"] == profile["period_y_px"] == 16


@pytest.mark.parametrize("theme", ("ORBIT", "ATLAS"))
@pytest.mark.parametrize("influence", (25, 50, 100))
def test_bottom_bleed_reaches_canvas_edge(theme, influence):
    analysis = analyze_reference(synthetic_reference("grid"))
    roles = resolve_render_roles(analysis, "strict", None)
    guide = make_guide(CreativeSettings(theme=theme, level="style", influence=influence),
                       VisualSignals(available=True), theme, "")
    image = Image.new("RGB", SCREEN_SIZE, roles.surface)
    draw_scene_background(image, theme, roles, "hud", guide)
    if theme == "ORBIT":
        assert image.getpixel((960, 1079)) == roles.surface_alt
    else:
        assert image.getpixel((1800, 1080 - round(380 * guide.scale))) == roles.surface_alt


def test_orbit_planet_is_scaled_as_complete_geometry():
    analysis = analyze_reference(synthetic_reference("grid"))
    roles = resolve_render_roles(analysis, "strict", None)
    guide = make_guide(CreativeSettings(theme="ORBIT", level="style", influence=100),
                       VisualSignals(available=True), "ORBIT", "")
    canvas = Image.new("RGB", SCREEN_SIZE, roles.surface)
    draw_scene_background(canvas, "ORBIT", roles, "title", guide)
    x0, y0, x1, y1 = guide.motif((0, 0, *SCREEN_SIZE))
    x = x0 + round(1600 * (x1-x0) / SCREEN_SIZE[0])
    y = y0 + round(540 * (y1-y0) / SCREEN_SIZE[1])
    assert canvas.getpixel((x, y)) != roles.surface
    assert canvas.getpixel((x1-1, y)) == roles.surface
@pytest.fixture(scope="module")
def grid_analysis():
    return analyze_reference(synthetic_reference("grid"))


def _structure(orientation="mixed", x=.5, *, modularity=0., openness=0.):
    return {"available": True, "orientation": orientation, "mass_center": {"x": x, "y": .5},
            "orientation_histogram": {}, "openness": openness, "modularity": modularity}


@pytest.mark.parametrize("theme", ART_DIRECTIONS)
def test_all_layouts_have_safe_and_different_title_and_hud_regions(theme, grid_analysis):
    variants = (
        _structure(), _structure("ascending", x=.35),
        _structure("vertical", modularity=.6), _structure(x=.32), _structure(openness=.8),
    )
    seen = {s.key: {} for s in STRATEGIES[theme]}
    for profile in variants:
        analysis = {**grid_analysis, "visual": {**grid_analysis["visual"], "structure": profile}}
        context = context_from_reference(analysis, CreativeSettings(theme=theme, level="composition", influence=100))
        plan = context.composition
        if seen[plan.strategy.key]:
            continue
        for kind in ("title", "hud"):
            result = generate_resource(context, kind)
            metadata = result.manifest["composition"]
            assert metadata["strategy"] == plan.strategy.key
            assert metadata["regions"] == plan.regions(kind)
            assert result.manifest["contrast_summary"]["min_ratio"] >= 4.5
            assert not result.manifest["auxiliary_colors"]
            seen[plan.strategy.key][kind] = sha256(result.png).hexdigest()
    for kind in ("title", "hud"):
        assert len({digests[kind] for digests in seen.values()}) == 3


def test_influence_zero_and_layout_threshold_are_deterministic(grid_analysis):
    baseline = CreativeSettings(theme="ORBIT")
    results = {}
    for level, influence in (("palette", 100), ("style", 0), ("composition", 0),
                             ("composition", 25), ("composition", 50), ("composition", 75),
                             ("composition", 100), ("style", 100)):
        settings = replace(baseline, level=level, influence=influence)
        context = context_from_reference(grid_analysis, settings)
        result = generate_resource(context, "title")
        assert result.png == generate_resource(context, "title").png
        results[level, influence] = result
    base = results["palette", 100]
    assert base.png == results["style", 0].png == results["composition", 0].png
    assert results["composition", 25].manifest["composition"]["strategy"] == "base-with-offsets"
    high = [results["composition", value] for value in (50, 75, 100)]
    assert len({item.manifest["composition"]["strategy"] for item in high}) == 1
    assert results["style", 100].png != high[-1].png


def test_mass_moves_interaction_opposite_the_illustration(grid_analysis):
    def composition(x):
        profile = _structure(x=x)
        analysis = {**grid_analysis, "visual": {**grid_analysis["visual"], "structure": profile}}
        return context_from_reference(analysis, CreativeSettings(theme="ORBIT", level="composition",
                                                                 influence=100)).composition
    left, right = composition(.28).regions("title"), composition(.72).regions("title")
    assert left["motif"][2] <= left["heading"][0] and right["heading"][2] <= right["motif"][0]


def test_auto_separates_regular_axial_and_dense_diagonal_signals():
    regular = VisualSignals(available=True, regularity=.9, axial=.96, symmetry=.94, density=.6)
    fractured = VisualSignals(available=True, regularity=.02, axial=.15, diagonal=.85, density=.93,
                              complexity=.83, symmetry=.21, mass_x=.76)
    assert recommend_theme(regular).recommended == "ORBIT"
    assert recommend_theme(fractured).recommended == "SYNAPSE"
