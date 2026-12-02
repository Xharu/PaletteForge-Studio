"""Unify catalogue provenance and private reference analysis for guided rendering."""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Literal, Mapping

from PIL import Image

from app.art_directions import ART_DIRECTIONS, ArtDirectionKey
from app.assets import build_credits_metadata
from app.composition import Composition, select_composition
from app.guidance import ENGINE_VERSION, CreativeSettings, RenderGuide, VisualSignals, make_guide, plain_text
from app.palette import FEATURE_NAMES, palette_features, rgb_to_hex
from app.reference_analysis import (
    DESCRIPTOR_SIDE, MAX_REFERENCE_BYTES, ReferenceAnalysis, ReferenceAnalysisError, _decode_reference, _fit_size,
)
from app.reference_descriptors import describe_reference
from app.repository import ArtworkRepository


@dataclass(frozen=True)
class Swatch:
    hex: str
    rgb: tuple[int, int, int]
    share: float


@dataclass(frozen=True)
class ThemeAffinity:
    theme: ArtDirectionKey
    score: float
    factors: tuple[tuple[str, float, float], ...]


@dataclass(frozen=True)
class Recommendation:
    recommended: ArtDirectionKey
    ranking: tuple[ThemeAffinity, ...]
    alternatives: tuple[ArtDirectionKey, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class GenerationContext:
    source_type: Literal["catalogue", "reference"]
    cma_id: int | None
    reference_hash: str | None
    credits: Mapping[str, Any]
    swatches: tuple[Swatch, ...]
    roles: Mapping[str, str]
    features: Mapping[str, float]
    visual: VisualSignals
    settings: CreativeSettings
    recommendation: Recommendation
    theme: ArtDirectionKey
    guide: RenderGuide
    warnings: tuple[str, ...]
    structure: Mapping[str, Any]
    composition: Composition | None
    engine_version: str = ENGINE_VERSION

    def palette_entry(self) -> dict[str, Any]:
        return {
            "palette": [{"hex": item.hex, "rgb": list(item.rgb), "share": item.share} for item in self.swatches],
            "roles": dict(self.roles),
        }


def _bounded(value: object, default: float = .5) -> float:
    if isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value):
        return min(1.0, max(0.0, value))
    return default


def _signals(visual: Mapping[str, Any], size: tuple[int, int]) -> VisualSignals:
    if not visual.get("available"):
        return VisualSignals()
    cells = [cell for cell in visual.get("spatial_cells", ()) if cell.get("visible_fraction", 0) >= .5]
    openness = sum(cell.get("low_detail", False) for cell in cells) / len(cells) if cells else .5
    weights = [_bounded(cell.get("mean_luma"), 0) * cell["visible_fraction"] for cell in cells]
    balance = (sum(weight * (cell["column"] + .5) / 3 for cell, weight in zip(cells, weights))
               / sum(weights)) if sum(weights) else .5
    focus = visual.get("focal_point") or {}
    structure = visual.get("structure") or {}
    signed_edges = structure.get("orientation") is not None
    hist = (structure.get("orientation_histogram") or {}) if signed_edges else {}
    mass = structure.get("mass_center") or {}
    w, h = size
    return VisualSignals(
        True, _bounded(visual.get("mean_luma")), _bounded(visual.get("global_contrast", .15)*3),
        _bounded(visual.get("edge_density", .125)*4), _bounded(visual.get("complexity")),
        (_bounded(visual.get("left_right_symmetry")) + _bounded(visual.get("top_bottom_symmetry"))) / 2,
        (_bounded(structure.get("axial_fraction"), 0) if signed_edges else
         0.0 if structure.get("available") else _bounded(visual.get("axis_aligned_edge_fraction"))),
        _bounded(structure.get("openness"), openness), w/(w+h),
        _bounded(focus.get("x"), balance), _bounded(focus.get("y")), balance,
        regularity=_bounded(structure.get("modularity"), 0),
        diagonal=_bounded(hist.get("ascending", 0) + hist.get("descending", 0), 0),
        organic=_bounded(structure.get("tendencies", {}).get("organic"), 0),
        horizontal_edges=_bounded(hist.get("horizontal"), 0), vertical_edges=_bounded(hist.get("vertical"), 0),
        mass_x=mass.get("x"), mass_y=mass.get("y"),
    )


def recommend_theme(signals: VisualSignals) -> Recommendation:
    """Scores express descriptive affinities, independently of trained models."""
    s = signals
    cx = s.focal_x if s.mass_x is None else s.mass_x
    cy = s.focal_y if s.mass_y is None else s.mass_y
    center = 1 - min(1.0, 2 * max(abs(cx-.5), abs(cy-.5)))
    rules = {
        "NOCTURNE": (("oscuridad", 1-s.luma, .31), ("simetría", s.symmetry, .22),
                     ("contraste", s.contrast, .25), ("formato vertical", 1-s.horizontal, .10),
                     ("bordes verticales", s.vertical_edges, .12)),
        "ATLAS": (("formato panorámico", s.horizontal, .24), ("bordes horizontales", s.horizontal_edges, .26),
                  ("complejidad media", 1-abs(s.complexity-.46), .20), ("centro de actividad", center, .13),
                  ("regiones despejadas", s.openness, .17)),
        "ORBIT": (("regularidad modular", s.regularity, .26), ("bordes axiales", s.axial, .26),
                  ("simetría", s.symmetry, .20), ("centro de actividad", center, .16),
                  ("estructura dispersa", 1-s.density, .12)),
        "SYNAPSE": (("densidad de bordes", s.density, .32), ("complejidad", s.complexity, .15),
                    ("bordes diagonales", s.diagonal, .22), ("asimetría", 1-s.symmetry, .12),
                    ("masa descentrada", 1-center, .09), ("densidad irregular", s.density*(1-s.regularity), .10)),
        "ELYSIUM": (("regiones despejadas", s.openness, .37), ("bordes escasos", 1-s.density, .28),
                    ("orientación distribuida", s.organic, .23), ("simetría", s.symmetry, .12)),
    }
    ranking = [
        ThemeAffinity(key, sum(value * weight for _, value, weight in rules[key]) if s.available else .5,
                      rules[key] if s.available else ())
        for key in ART_DIRECTIONS
    ]
    ranking.sort(key=lambda entry: -entry.score)
    warnings = ["HEURISTIC_AFFINITIES"]
    if not s.available:
        warnings.append("VISUAL_DESCRIPTORS_UNAVAILABLE_DEFAULT_ORDER")
    return Recommendation(ranking[0].theme, tuple(ranking), tuple(x.theme for x in ranking[1:]), tuple(warnings))


def _swatches(items: list[dict[str, Any]], roles: Mapping[str, str]) -> tuple[Swatch, ...]:
    colors: list[Swatch] = []
    for item in items:
        rgb = tuple(item["rgb"])
        share = item["share"]
        if (len(rgb) != 3 or any(type(c) is not int or not 0 <= c <= 255 for c in rgb)
                or rgb_to_hex(rgb) != item["hex"] or type(share) not in (float, int) or not 0 < share <= 1):
            raise ValueError("Muestra cromática no válida")
        colors.append(Swatch(item["hex"], rgb, share))
    distinct = {item.hex for item in colors}
    if len(colors) != 5 or len(distinct) != 5 or not math.isclose(
            math.fsum(item.share for item in colors), 1, abs_tol=1e-6):
        raise ValueError("Se requieren cinco colores distintos y shares con suma unitaria")
    if set(roles) != {"light", "dark", "accent"} or not set(roles.values()) <= distinct:
        raise ValueError("Roles cromáticos no válidos")
    return tuple(colors)


def _context(source: Literal["catalogue", "reference"], cma_id: int | None, digest: str | None,
             credits: dict[str, Any], items: list[dict[str, Any]], roles: dict[str, str],
             signals: VisualSignals, settings: CreativeSettings, warnings: tuple[str, ...],
             features: Mapping[str, float] | None = None, structure: dict[str, Any] | None = None) -> GenerationContext:
    colors = _swatches(items, roles)
    expected_features = palette_features([item.rgb for item in colors], [item.share for item in colors])
    if features is not None and (set(features) != set(FEATURE_NAMES) or any(
            not math.isclose(features[key], expected_features[key], rel_tol=1e-10, abs_tol=1e-10)
            for key in FEATURE_NAMES)):
        raise ValueError("El vector de referencia no corresponde a la paleta")
    recommendation = recommend_theme(signals)
    theme = recommendation.recommended if settings.theme == "AUTO" else settings.theme
    guide = make_guide(settings, signals, theme, digest or f"cma:{cma_id}")
    profile = structure or {}
    return GenerationContext(
        source, cma_id, digest, MappingProxyType(dict(credits)), colors, MappingProxyType(dict(roles)),
        MappingProxyType(expected_features if features is None else {key: features[key] for key in FEATURE_NAMES}),
        signals, settings, recommendation, theme, guide,
        tuple(dict.fromkeys((*warnings, *recommendation.warnings))), MappingProxyType(profile),
        select_composition(theme, profile, settings),
    )


def context_from_reference(analysis: ReferenceAnalysis, settings: CreativeSettings = CreativeSettings(),
                           *, author: str | None = None) -> GenerationContext:
    digest = analysis["sha256"]
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Hash SHA-256 de referencia no válido")
    credits = {"source": "Referencia aportada por el usuario", "license": None,
               "artist": plain_text(author, "author", 64)}
    return _context("reference", None, digest, credits, analysis["palette"], analysis["roles"],
                    _signals(analysis["visual"], analysis["oriented_dimensions"]), settings,
                    (*analysis["warnings"], "EXPERIMENTAL_OUT_OF_DISTRIBUTION"), analysis["features"],
                    analysis["visual"].get("structure"))


def context_from_catalogue(repo: ArtworkRepository, artwork_id: int,
                           settings: CreativeSettings = CreativeSettings()) -> GenerationContext:
    if type(artwork_id) is not int or artwork_id <= 0:
        raise ValueError("Se requiere un identificador CMA real")
    artwork, palette = repo.get_artwork(artwork_id), repo.get_palette(artwork_id)
    if not artwork or not palette or artwork.get("license") != "CC0":
        raise ValueError("Obra CC0 del catálogo no disponible")
    digest = None
    signals = VisualSignals()
    structure = None
    warnings: tuple[str, ...] = ()
    try:
        with repo.get_cached_image_path(artwork_id).open("rb") as source:
            data = source.read(MAX_REFERENCE_BYTES+1)
        decoded = _decode_reference(data)
        digest = hashlib.sha256(data).hexdigest()
        with decoded.image as image:
            size = _fit_size(image.size, DESCRIPTOR_SIDE, DESCRIPTOR_SIDE)
            with image.resize(size, Image.Resampling.BILINEAR) as sample:
                diversity = -sum(s["share"]*math.log(s["share"]) for s in palette["palette"]) / math.log(5)
                visual = describe_reference(sample, palette["palette"], diversity)
                signals = _signals(visual, image.size)
                structure = visual.get("structure")
        warnings = tuple(decoded.warnings)
    except (OSError, ReferenceAnalysisError):
        warnings = ("CATALOGUE_IMAGE_UNAVAILABLE",)
    return _context("catalogue", artwork_id, digest, build_credits_metadata(artwork), palette["palette"],
                    palette["roles"], signals, settings, warnings, structure=structure)
