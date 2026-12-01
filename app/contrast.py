"""WCAG relative luminance, contrast ratio, and palette accessibility evaluation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

MIN_TEXT_CONTRAST: float = 4.5


def _linearize_channel(channel_8bit: int) -> float:
    """Convert an 8-bit sRGB channel (0-255) to linear RGB."""
    srgb = max(0.0, min(1.0, channel_8bit / 255.0))
    if srgb <= 0.04045:
        return srgb / 12.92
    return ((srgb + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: Sequence[int]) -> float:
    """Compute WCAG 2.1 relative luminance in [0.0, 1.0] for an RGB triplet."""
    r_lin = _linearize_channel(int(rgb[0]))
    g_lin = _linearize_channel(int(rgb[1]))
    b_lin = _linearize_channel(int(rgb[2]))
    return 0.2126 * r_lin + 0.7152 * g_lin + 0.0722 * b_lin


def contrast_ratio(rgb_a: Sequence[int], rgb_b: Sequence[int]) -> float:
    """Compute WCAG contrast ratio (>= 1.0) between two RGB colors."""
    lum_a = relative_luminance(rgb_a)
    lum_b = relative_luminance(rgb_b)
    lighter = max(lum_a, lum_b)
    darker = min(lum_a, lum_b)
    return (lighter + 0.05) / (darker + 0.05)


@dataclass(frozen=True)
class ContrastPair:
    """A pair of palette colors and their WCAG contrast ratio."""

    bg_hex: str
    fg_hex: str
    ratio: float
    passes_aa: bool


def evaluate_palette_contrast(
    palette: Iterable[dict],
    min_ratio: float = MIN_TEXT_CONTRAST,
) -> dict:
    """Evaluate all ordered color pairs in a palette for text contrast.

    Returns a dictionary with `accessible` (bool), `max_ratio` (float),
    `best_pair` (dict | None), and `passing_pairs` (list[dict]).
    """
    items = list(palette)
    best: ContrastPair | None = None
    passing: list[dict] = []

    for i, bg in enumerate(items):
        for j, fg in enumerate(items):
            if i == j:
                continue
            ratio = contrast_ratio(bg["rgb"], fg["rgb"])
            passes = ratio >= min_ratio
            pair = ContrastPair(
                bg_hex=str(bg["hex"]),
                fg_hex=str(fg["hex"]),
                ratio=round(ratio, 4),
                passes_aa=passes,
            )
            if best is None or pair.ratio > best.ratio:
                best = pair
            if passes:
                passing.append(
                    {
                        "bg_hex": pair.bg_hex,
                        "fg_hex": pair.fg_hex,
                        "ratio": pair.ratio,
                    }
                )

    passing.sort(key=lambda p: (-p["ratio"], p["bg_hex"], p["fg_hex"]))
    return {
        "accessible": bool(best is not None and best.ratio >= min_ratio),
        "min_required": min_ratio,
        "max_ratio": best.ratio if best is not None else 0.0,
        "best_pair": (
            {
                "bg_hex": best.bg_hex,
                "fg_hex": best.fg_hex,
                "ratio": best.ratio,
                "passes_aa": best.passes_aa,
            }
            if best is not None
            else None
        ),
        "passing_pairs_count": len(passing),
        "passing_pairs": passing,
    }
