"""K-means palette extraction, canonicalization, role assignment, and 38 features."""

from __future__ import annotations

import colorsys
import math
from typing import Any, Sequence

import numpy as np
from numpy.typing import NDArray
from PIL import Image
from sklearn.cluster import KMeans

from app.config import K_CLUSTERS, PALETTE_WIDTH, RANDOM_SEED
from app.contrast import relative_luminance

FEATURE_NAMES: tuple[str, ...] = tuple(
    [
        f"c{i}_{suffix}"
        for i in range(K_CLUSTERS)
        for suffix in ("r", "g", "b", "h", "s", "v", "share")
    ]
    + ["mean_s", "mean_v", "std_v"]
)


class DegeneratePaletteError(ValueError):
    """Raised when an image or palette does not yield 5 distinct effective colors."""


def rgb_to_hex(rgb: Sequence[int]) -> str:
    """Format an RGB triplet (0-255) as uppercase #RRGGBB."""
    r, g, b = (max(0, min(255, int(c))) for c in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Parse #RRGGBB into an integer (R, G, B) tuple."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Invalid HEX color: {hex_color!r}")
    return (
        int(cleaned[0:2], 16),
        int(cleaned[2:4], 16),
        int(cleaned[4:6], 16),
    )


def canonicalize_palette(
    colors_rgb: Sequence[Sequence[float | int]],
    shares: Sequence[float],
    require_distinct: bool = True,
) -> tuple[list[tuple[int, int, int]], list[float]]:
    """Round/clamp RGB to 0-255, normalize shares, and sort deterministically.

    Order: share descending, tie-break by (R, G, B) ascending.
    """
    if len(colors_rgb) != K_CLUSTERS or len(shares) != K_CLUSTERS:
        raise ValueError(f"Expected {K_CLUSTERS} colors and shares.")

    clean_colors: list[tuple[int, int, int]] = []
    clean_shares: list[float] = []
    for color, share in zip(colors_rgb, shares):
        if len(color) != 3:
            raise ValueError("Each color must have 3 RGB components.")
        rgb = tuple(max(0, min(255, int(round(float(c))))) for c in color)
        s = float(share)
        if not math.isfinite(s) or s < 0.0:
            raise ValueError(f"Invalid non-finite or negative share: {share!r}")
        clean_colors.append((rgb[0], rgb[1], rgb[2]))
        clean_shares.append(s)

    total_share = sum(clean_shares)
    if not math.isfinite(total_share) or total_share <= 0.0:
        raise ValueError("Sum of shares must be positive and finite.")

    norm_shares = [s / total_share for s in clean_shares]
    paired = sorted(
        zip(clean_colors, norm_shares),
        key=lambda item: (-item[1], item[0]),
    )

    sorted_colors = [item[0] for item in paired]
    sorted_shares = [item[1] for item in paired]

    if require_distinct and len(set(sorted_colors)) < K_CLUSTERS:
        raise DegeneratePaletteError(
            "Rounded palette has duplicate RGB centers; excluding degenerate artwork."
        )

    return sorted_colors, sorted_shares


def assign_roles(palette_items: Sequence[dict[str, Any]]) -> dict[str, str]:
    """Assign dark, light, and accent roles using WCAG luminance and HSV saturation."""
    if len(palette_items) != K_CLUSTERS:
        raise ValueError(f"Expected {K_CLUSTERS} palette items.")

    luminances = [relative_luminance(item["rgb"]) for item in palette_items]
    dark_idx = min(range(len(palette_items)), key=lambda i: (luminances[i], i))

    remaining_for_light = [i for i in range(len(palette_items)) if i != dark_idx]
    light_idx = max(remaining_for_light, key=lambda i: (luminances[i], -i))

    remaining_for_accent = [
        i for i in range(len(palette_items)) if i not in (dark_idx, light_idx)
    ]

    def _saturation(idx: int) -> float:
        r, g, b = palette_items[idx]["rgb"]
        return colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)[1]

    accent_idx = max(remaining_for_accent, key=lambda i: (_saturation(i), -i))

    return {
        "dark": str(palette_items[dark_idx]["hex"]),
        "light": str(palette_items[light_idx]["hex"]),
        "accent": str(palette_items[accent_idx]["hex"]),
    }


def palette_features(
    colors_rgb: Sequence[Sequence[float | int]],
    shares: Sequence[float],
    canonicalize: bool = True,
) -> dict[str, float]:
    """Build the 38-feature dictionary shared between training and API inference."""
    if canonicalize:
        norm_colors, norm_shares = canonicalize_palette(
            colors_rgb, shares, require_distinct=False
        )
    else:
        norm_colors = [(int(c[0]), int(c[1]), int(c[2])) for c in colors_rgb]
        norm_shares = [float(s) for s in shares]

    features: dict[str, float] = {}
    s_values: list[float] = []
    v_values: list[float] = []

    for i, ((r, g, b), share) in enumerate(zip(norm_colors, norm_shares)):
        h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        features[f"c{i}_r"] = float(r)
        features[f"c{i}_g"] = float(g)
        features[f"c{i}_b"] = float(b)
        features[f"c{i}_h"] = float(h)
        features[f"c{i}_s"] = float(s)
        features[f"c{i}_v"] = float(v)
        features[f"c{i}_share"] = float(share)
        s_values.append(s)
        v_values.append(v)

    mean_s = sum(sh * s for sh, s in zip(norm_shares, s_values))
    mean_v = sum(sh * v for sh, v in zip(norm_shares, v_values))
    var_v = sum(sh * ((v - mean_v) ** 2) for sh, v in zip(norm_shares, v_values))
    std_v = math.sqrt(max(0.0, var_v))

    features["mean_s"] = float(mean_s)
    features["mean_v"] = float(mean_v)
    features["std_v"] = float(std_v)
    return features


def features_from_hex_payload(
    hex_colors: Sequence[str],
    shares: Sequence[float],
) -> dict[str, float]:
    """Convert API HEX/share payload into the exact 38-feature representation."""
    rgb_colors = [hex_to_rgb(c) for c in hex_colors]
    return palette_features(rgb_colors, shares, canonicalize=True)


def extract_palette_from_image(
    img: Image.Image,
    k: int = K_CLUSTERS,
    width: int = PALETTE_WIDTH,
    random_state: int = RANDOM_SEED,
) -> dict[str, Any]:
    """Extract canonical 5-color palette, roles, and 38 features from a PIL image."""
    if img.width <= 0 or img.height <= 0:
        raise DegeneratePaletteError("Image has zero width or height.")

    target_height = max(1, int(width * img.height / img.width))
    small = img.convert("RGB").resize((width, target_height), Image.Resampling.BILINEAR)
    pixels = np.asarray(small, dtype=np.float64).reshape(-1, 3)

    result = extract_palette_from_pixels(pixels, k=k, random_state=random_state)
    for item in result["palette"]:
        item["share"] = round(item["share"], 8)
    return result


def extract_palette_from_pixels(
    pixels: NDArray[np.float64],
    k: int = K_CLUSTERS,
    random_state: int = RANDOM_SEED,
) -> dict[str, Any]:
    """Fit a canonical palette to prepared RGB pixels and retain exact shares."""
    unique_pixels = np.unique(pixels, axis=0)
    if len(unique_pixels) < k:
        raise DegeneratePaletteError(
            f"Image has only {len(unique_pixels)} unique colors (< {k})."
        )

    km = KMeans(n_clusters=k, n_init=10, random_state=random_state)
    km.fit(pixels)
    counts = np.bincount(km.labels_, minlength=k)
    if len(counts) < k or np.any(counts == 0):
        raise DegeneratePaletteError("K-means produced fewer than 5 effective clusters.")

    raw_shares = (counts / len(pixels)).tolist()
    raw_centers = km.cluster_centers_.tolist()

    colors, shares = canonicalize_palette(raw_centers, raw_shares, require_distinct=True)
    palette_items = [
        {
            "hex": rgb_to_hex(rgb),
            "rgb": [rgb[0], rgb[1], rgb[2]],
            "share": share,
        }
        for rgb, share in zip(colors, shares)
    ]
    roles = assign_roles(palette_items)
    feats = palette_features(colors, shares, canonicalize=False)

    return {
        "palette": palette_items,
        "roles": roles,
        "features": feats,
    }
