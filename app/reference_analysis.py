"""Analyze one private image in memory for Reference-Guided Creative Studio."""

from __future__ import annotations

import hashlib
import math
import struct
from dataclasses import dataclass
from io import BytesIO
from typing import Any, TypedDict

import numpy as np
from numpy.typing import NDArray
from PIL import Image, ImageCms, ImageOps

from app.config import K_CLUSTERS, PALETTE_WIDTH
from app.contrast import MIN_TEXT_CONTRAST, contrast_ratio, relative_luminance
from app.palette import DegeneratePaletteError, extract_palette_from_pixels
from app.reference_descriptors import describe_reference, visible_pixels
from app.reference_images import (
    MAX_REFERENCE_BYTES, MAX_REFERENCE_PIXELS, MAX_REFERENCE_SIDE,
    ImageFormat, ReferenceAnalysisError, _validate_image_header, check_raster_input,
)

REFERENCE_ANALYSIS_VERSION = "1.0"
MAX_PROFILE_BYTES = 1_048_576
MAX_PALETTE_HEIGHT = 320
DESCRIPTOR_SIDE = 160
AAA_TEXT_CONTRAST = 7.0

class ReferenceAnalysis(TypedDict):
    reference_id: str
    sha256: str
    engine_version: str
    format: ImageFormat
    original_dimensions: tuple[int, int]
    oriented_dimensions: tuple[int, int]
    palette_dimensions: tuple[int, int]
    descriptor_dimensions: tuple[int, int]
    palette: list[dict[str, Any]]
    roles: dict[str, str]
    features: dict[str, float]
    chromatic: dict[str, Any]
    contrast: dict[str, Any]
    visual: dict[str, Any]
    warnings: list[str]


@dataclass(frozen=True)
class _DecodedReference:
    format: ImageFormat
    original_dimensions: tuple[int, int]
    image: Image.Image
    warnings: list[str]


def _normalize_srgb(source: Image.Image, warnings: list[str]) -> Image.Image:
    profile = source.info.get("icc_profile")
    transparency = source.info.get("transparency")
    if profile is None and transparency is None and source.mode in {"RGB", "RGBA"}:
        # The caller owns this fully loaded raster. Exiting ImageFile's
        # context closes the file, while the returned raster remains usable.
        source.info.clear()
        return source

    alpha = None
    color = source
    if source.mode.startswith("I"):
        # Pillow decodes 16-bit grayscale PNG to an integer mode. Scale the full range.
        color = source.convert("I").point(lambda value: value / 257).convert("L")
        if isinstance(transparency, int):
            opacity = (np.asarray(source) != transparency).astype(np.uint8)
            opacity *= 255
            alpha = Image.fromarray(opacity)
    elif "A" in source.getbands():
        alpha = source.getchannel("A")
    elif transparency is not None:
        alpha = source.convert("RGBA").getchannel("A")

    if profile is not None:
        try:
            if not isinstance(profile, bytes) or len(profile) > MAX_PROFILE_BYTES:
                raise ValueError("Unsupported ICC profile size")
            if color.mode not in {"RGB", "L", "CMYK", "LAB"}:
                color = color.convert("L" if color.mode in {"1", "LA"} else "RGB")
            color = ImageCms.profileToProfile(
                color, BytesIO(profile), ImageCms.createProfile("sRGB"), outputMode="RGB"
            )
        except (ImageCms.PyCMSError, OSError, ValueError):
            warnings.append("ICC_PROFILE_IGNORED")
    elif source.mode == "CMYK":
        warnings.append("UNTAGGED_CMYK_APPROXIMATION")

    normalized = color if color is not source and color.mode == "RGB" else color.convert("RGB")
    if alpha is not None:
        normalized.putalpha(alpha)
    normalized.info.clear()
    return normalized


def _verify_png(stream: BytesIO) -> None:
    with Image.open(stream, formats=["PNG"]) as image:
        _validate_image_header(image)
        image.verify()
    stream.seek(0)


def _decode_reference(data: bytes) -> _DecodedReference:
    image_format = check_raster_input(data)
    warnings: list[str] = []
    try:
        with BytesIO(data) as stream:
            if image_format == "PNG":
                _verify_png(stream)
            with Image.open(stream, formats=[image_format]) as source:
                _validate_image_header(source)
                original_size = source.size
                source.load()
                ImageOps.exif_transpose(source, in_place=True)
                normalized = _normalize_srgb(source, warnings)
    except ReferenceAnalysisError:
        raise
    except Image.DecompressionBombError:
        raise ReferenceAnalysisError(
            "REFERENCE_TOO_LARGE", "Las dimensiones de la referencia exceden el límite seguro."
        ) from None
    except (OSError, ValueError, SyntaxError, EOFError, struct.error):
        raise ReferenceAnalysisError(
            "INVALID_REFERENCE_IMAGE", "No se pudo decodificar una imagen válida y completa."
        ) from None
    return _DecodedReference(image_format, original_size, normalized, warnings)


def _fit_size(size: tuple[int, int], width: int, height: int) -> tuple[int, int]:
    w, h = size
    if w <= width and h <= height:
        return size
    if width * h <= height * w:
        return width, max(1, width * h // w)
    return max(1, height * w // h), height


def _visible_rgb(sample: Image.Image) -> NDArray[np.uint8]:
    return np.asarray(sample, dtype=np.uint8)[..., :3][visible_pixels(sample)]


def _analyze_palette(image: Image.Image, size: tuple[int, int]) -> dict[str, Any]:
    # Guard against interpolation creating apparent diversity from a low-color source.
    with image.resize(size, Image.Resampling.NEAREST) as nearest:
        unique = np.unique(_visible_rgb(nearest), axis=0)
    if len(unique) < K_CLUSTERS:
        raise ReferenceAnalysisError(
            "INSUFFICIENT_VISIBLE_COLORS",
            "La muestra necesita al menos cinco colores visibles distintos.",
        )

    try:
        with image.resize(size, Image.Resampling.BILINEAR) as sample:
            return extract_palette_from_pixels(_visible_rgb(sample).astype(np.float64))
    except DegeneratePaletteError:
        raise ReferenceAnalysisError(
            "INSUFFICIENT_VISIBLE_COLORS",
            "La muestra no produjo cinco colores representativos distintos.",
        ) from None


def _chromatic_details(palette: list[dict[str, Any]], features: dict[str, float]) -> dict[str, Any]:
    saturation = [features[f"c{i}_s"] for i in range(len(palette))]
    accent_order = sorted(range(1, len(palette)), key=lambda i: (-saturation[i], i))
    temperature = 0.0
    entropy = 0.0
    for item in palette:
        red, _, blue = item["rgb"]
        share = item["share"]
        if red + blue:
            temperature += share * (red - blue) / (red + blue)
        entropy -= share * math.log(share)

    return {
        "dominant": palette[0]["hex"],
        "secondary": [item["hex"] for item in palette[1:]],
        "accent_candidates": [palette[i]["hex"] for i in accent_order],
        "swatches": [
            {
                "hex": item["hex"],
                "relative_luminance": relative_luminance(item["rgb"]),
                "saturation": saturation[i],
            }
            for i, item in enumerate(palette)
        ],
        "temperature_index": temperature,
        "diversity": min(1.0, entropy / math.log(len(palette))),
    }


def _contrast_details(palette: list[dict[str, Any]]) -> dict[str, Any]:
    pairs = []
    for background in palette:
        for foreground in palette:
            if background is foreground:
                continue
            ratio = contrast_ratio(background["rgb"], foreground["rgb"])
            pairs.append({"bg_hex": background["hex"], "fg_hex": foreground["hex"], "ratio": ratio})
    pairs.sort(key=lambda pair: (-pair["ratio"], pair["bg_hex"], pair["fg_hex"]))
    return {
        "max_ratio": pairs[0]["ratio"],
        "best_pair": pairs[0],
        "aa_pairs": [pair for pair in pairs if pair["ratio"] >= MIN_TEXT_CONTRAST],
        "aaa_pairs": [pair for pair in pairs if pair["ratio"] >= AAA_TEXT_CONTRAST],
    }


def analyze_reference(data: bytes) -> ReferenceAnalysis:
    """Return deterministic analysis of encoded image bytes without retaining the file."""
    if not isinstance(data, bytes):
        raise TypeError("analyze_reference expects encoded image bytes")

    decoded = _decode_reference(data)
    with decoded.image as image:
        oriented_size = image.size
        palette_size = _fit_size(oriented_size, PALETTE_WIDTH, MAX_PALETTE_HEIGHT)
        descriptor_size = _fit_size(oriented_size, DESCRIPTOR_SIDE, DESCRIPTOR_SIDE)
        result = _analyze_palette(image, palette_size)
        chromatic = _chromatic_details(result["palette"], result["features"])
        with image.resize(descriptor_size, Image.Resampling.BILINEAR) as sample:
            visual = describe_reference(sample, result["palette"], chromatic["diversity"])

    digest = hashlib.sha256(data).hexdigest()
    return {
        "reference_id": f"sha256:{digest}",
        "sha256": digest,
        "engine_version": REFERENCE_ANALYSIS_VERSION,
        "format": decoded.format,
        "original_dimensions": decoded.original_dimensions,
        "oriented_dimensions": oriented_size,
        "palette_dimensions": palette_size,
        "descriptor_dimensions": descriptor_size,
        "palette": result["palette"],
        "roles": result["roles"],
        "features": result["features"],
        "chromatic": chromatic,
        "contrast": _contrast_details(result["palette"]),
        "visual": visual,
        "warnings": [*decoded.warnings, "EXPERIMENTAL_OUT_OF_DISTRIBUTION"],
    }
