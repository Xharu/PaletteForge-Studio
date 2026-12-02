"""Local entry points for guided PNG and kit ZIP generation."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any, Literal

from PIL import Image

from app.adaptive_screens import render_adaptive_screen
from app.assets import ASSET_VERSION, pack_asset_zip, render_components_atlas, render_inventory_card, render_loading_screen
from app.contrast import MIN_TEXT_CONTRAST, contrast_ratio
from app.generation_context import GenerationContext
from app.guided_print import render_guided_poster
from app.palette import hex_to_rgb, rgb_to_hex
from app.print_poster import PRINT_SIZE, image_to_png_bytes_dpi
from app.reference_analysis import MAX_REFERENCE_BYTES, _decode_reference
from app.render import (
    POSTER_SIZE, ContrastEntry, image_to_png_bytes, render_hud_screen, render_title_screen,
    resolve_render_roles,
)

ResourceKind = Literal["title", "hud", "card", "loading", "components", "poster", "print"]
_RENDERERS = {
    "title": render_title_screen, "hud": render_hud_screen,
    "card": render_inventory_card, "loading": render_loading_screen, "components": render_components_atlas,
}


@dataclass(frozen=True)
class GuidedResource:
    png: bytes
    manifest: dict[str, Any]


@dataclass(frozen=True)
class GuidedKit:
    zip_bytes: bytes
    manifest: dict[str, Any]
    credits: dict[str, Any]


def _provenance(context: GenerationContext) -> dict[str, Any]:
    settings = context.settings
    metadata = {
        "source_type": context.source_type, "reference_hash": context.reference_hash,
        "variant": context.theme, "requested_theme": settings.theme, "generation_mode": settings.mode,
        "level": settings.level, "influence": settings.influence, "seed": settings.seed,
        "variation": settings.variation, "content": asdict(settings.content), "engine_version": context.engine_version,
        "render_parameters": {k: value for k, value in asdict(context.guide).items() if k != "content"},
        "palette": context.palette_entry()["palette"], "palette_hex": [item.hex for item in context.swatches],
        "warnings": list(context.warnings), "credits": dict(context.credits),
    }
    if context.cma_id is not None:
        metadata["artwork_id"] = context.cma_id
    return metadata


def _contrast(audit: list[ContrastEntry]) -> dict[str, Any]:
    ratios = [contrast_ratio(hex_to_rgb(item.bg_hex), hex_to_rgb(item.fg_hex)) for item in audit]
    if not ratios or min(ratios) < MIN_TEXT_CONTRAST:
        raise ValueError("El recurso no alcanza el contraste mínimo de texto")
    return {"elements_audited": len(audit), "min_ratio": round(min(ratios), 4), "all_pass_4_5": True}


def _source_image(context: GenerationContext, data: bytes | None) -> Image.Image:
    if (not isinstance(data, bytes) or len(data) > MAX_REFERENCE_BYTES
            or hashlib.sha256(data).hexdigest() != context.reference_hash):
        raise ValueError("La imagen autorizada debe coincidir con el SHA-256 de la fuente")
    return _decode_reference(data).image


def _composition_metadata(context: GenerationContext, kind: str) -> dict[str, Any]:
    plan = context.composition
    if plan is not None and kind in ("title", "hud"):
        return {"strategy": plan.strategy.key, "reason": plan.reason, "regions": plan.regions(kind),
                "mirrored": plan.mirrored}
    if context.guide.composition_strength:
        strategy = {"card": "card-emblem", "loading": "loading-focus", "components": "atlas-spacing",
                    "poster": "editorial-plate", "print": "editorial-plate", "kit": "kit-resource-layouts"}
        return {"strategy": strategy.get(kind, "base-with-offsets"), "reason": "bounded_coordinates"}
    return {"strategy": "historical-structure", "reason": "base_structure"}


def _used_auxiliary(image: Image.Image, context: GenerationContext, allowed: tuple[str, ...]) -> list[str]:
    """Check the small color set in Pillow without materializing millions of Python tuples."""
    palette = {swatch.rgb for swatch in context.swatches}
    auxiliaries = {hex_to_rgb(value) for value in allowed}
    colors = image.getcolors(maxcolors=len(palette | auxiliaries)+1)
    if colors is None:
        raise ValueError("El recurso contiene colores fuera de la política cromática")
    present = set()
    for _, color in colors:
        if image.mode == "RGBA":
            if color[3] == 0:
                continue
            if color[3] != 255:
                raise ValueError("El recurso contiene una transparencia no binaria")
        present.add(color[:3])
    extras = present - palette
    if not extras <= auxiliaries:
        raise ValueError("El recurso contiene colores fuera de la política cromática")
    return sorted(rgb_to_hex(color) for color in extras)


def generate_resource(context: GenerationContext, kind: ResourceKind, *,
                      include_original: bool = False, original_bytes: bytes | None = None) -> GuidedResource:
    """Generate one resource. A source raster requires explicit consent on each poster call."""
    if not isinstance(kind, str) or (kind not in _RENDERERS and kind not in ("poster", "print")):
        raise ValueError("Tipo de recurso no admitido")
    if (type(include_original) is not bool or (include_original and kind not in ("poster", "print"))
            or (original_bytes is not None and not include_original)):
        raise ValueError("La inclusión de la referencia solo se autoriza explícitamente para pósteres")
    palette = context.palette_entry()
    components = None
    if kind in ("poster", "print"):
        roles = resolve_render_roles(palette, context.settings.mode, context.guide)
        size = PRINT_SIZE if kind == "print" else POSTER_SIZE
        if include_original:
            with _source_image(context, original_bytes) as original:
                image, audit = render_guided_poster(context, roles, size, original)
        else:
            image, audit = render_guided_poster(context, roles, size, None)
    elif context.composition is not None and kind in ("title", "hud"):
        roles = resolve_render_roles(palette, context.settings.mode, context.guide)
        image, audit, roles = render_adaptive_screen(context.theme, roles, context.guide, context.composition, kind)
    else:
        result = _RENDERERS[kind]({}, palette, variant=context.theme, mode=context.settings.mode, guide=context.guide)
        image, audit, roles = result[:3]
        if kind == "components":
            components = result[3]

    with image:
        auxiliary = _used_auxiliary(image, context, roles.auxiliary_colors)
        png = image_to_png_bytes_dpi(image) if kind == "print" else image_to_png_bytes(image)
        file = {"filename": f"{kind}.png", "width": image.width, "height": image.height,
                "mode": image.mode, "format": "PNG"}
        if kind == "print":
            file["dpi"] = [300, 300]
        if components is not None:
            file["components"] = components
    return GuidedResource(png, {
        **_provenance(context), "strict_five_colors": context.settings.mode == "strict",
        "visual_profile": dict(context.structure), "composition": _composition_metadata(context, kind),
        "auxiliary_colors": auxiliary, "original_included": include_original,
        "original_treatment": "quantized_to_palette" if include_original else None,
        "contrast_summary": _contrast(audit), "contrast_audit": [asdict(row) for row in audit],
        "files": [file],
    })


def generate_kit(context: GenerationContext) -> GuidedKit:
    payloads = {}
    files, contrast, auxiliary = [], [], set()
    for kind in ("card", "loading", "components"):
        resource = generate_resource(context, kind)
        payloads[f"{kind}.png"] = resource.png
        files.extend({**file, "composition": resource.manifest["composition"]} for file in resource.manifest["files"])
        contrast.extend(resource.manifest["contrast_audit"])
        auxiliary.update(resource.manifest["auxiliary_colors"])
    credits = dict(context.credits)
    manifest = {
        **_provenance(context), "asset_version": ASSET_VERSION, "files": files,
        "visual_profile": dict(context.structure), "composition": _composition_metadata(context, "kit"),
        "auxiliary_colors": sorted(auxiliary), "original_included": False,
        "strict_five_colors": context.settings.mode == "strict",
        "contrast_summary": _contrast([ContrastEntry(**row) for row in contrast]), "contrast_audit": contrast,
    }
    for name, data in (("manifest.json", manifest), ("credits.json", credits)):
        payloads[name] = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")
    return GuidedKit(pack_asset_zip(payloads.items()), manifest, credits)
