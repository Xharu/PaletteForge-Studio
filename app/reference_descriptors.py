"""Bounded, interpretable diagnostics for a normalized reference sample."""

from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import NDArray
from PIL import Image

MIN_VISIBLE_ALPHA = 128
EDGE_THRESHOLD = 0.12
GRID_SIZE = 3
ORIENTATIONS = ("horizontal", "descending", "vertical", "ascending")


def visible_pixels(sample: Image.Image) -> NDArray[np.bool_]:
    if sample.mode == "RGBA":
        return np.asarray(sample.getchannel("A")) >= MIN_VISIBLE_ALPHA
    return np.ones((sample.height, sample.width), dtype=np.bool_)


def _gradient(
    luma: NDArray[np.float64], visible: NDArray[np.bool_]
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.bool_]]:
    horizontal = visible[:, :-1] & visible[:, 1:]
    vertical = visible[:-1, :] & visible[1:, :]
    dx = np.zeros_like(luma)
    dy = np.zeros_like(luma)
    dx[:, :-1] = np.abs(np.diff(luma, axis=1)) * horizontal
    dy[:-1, :] = np.abs(np.diff(luma, axis=0)) * vertical
    eligible = np.zeros_like(visible)
    eligible[:, :-1] = horizontal
    eligible[:-1, :] |= vertical
    return dx, dy, eligible


def _symmetry(
    luma: NDArray[np.float64], visible: NDArray[np.bool_], axis: int
) -> float | None:
    overlap = visible & np.flip(visible, axis=axis)
    if not overlap.any():
        return None
    difference = np.abs(luma - np.flip(luma, axis=axis))
    return float(1.0 - difference[overlap].mean())


def _spatial_cells(
    luma: NDArray[np.float64],
    visible: NDArray[np.bool_],
    indices: NDArray[np.intp],
    edges: NDArray[np.bool_],
    eligible: NDArray[np.bool_],
    color_count: int,
) -> list[dict[str, Any]]:
    height, width = luma.shape
    cells: list[dict[str, Any]] = []
    for row in range(GRID_SIZE):
        y = slice(row * height // GRID_SIZE, (row + 1) * height // GRID_SIZE)
        for column in range(GRID_SIZE):
            x = slice(column * width // GRID_SIZE, (column + 1) * width // GRID_SIZE)
            mask = visible[y, x]
            count = int(mask.sum())
            eligible_count = int(eligible[y, x].sum())
            shares = (
                (np.bincount(indices[y, x][mask], minlength=color_count) / count).tolist()
                if count else None
            )
            density = float(edges[y, x].sum() / eligible_count) if eligible_count else None
            coverage = count / mask.size if mask.size else 0.0
            cells.append({
                "row": row,
                "column": column,
                "visible_fraction": coverage,
                "mean_luma": float(luma[y, x][mask].mean()) if count else None,
                "palette_shares": shares,
                "edge_density": density,
                "low_detail": coverage >= 0.5 and density is not None and density <= 0.08,
            })
    return cells


def _periodicity(profile: NDArray[np.float64]) -> tuple[float, int | None]:
    """Find a repeated spacing in a bounded one-dimensional edge profile."""
    if profile.size < 16 or profile.max() < .02:
        return 0.0, None
    peaks = (profile[1:-1] > profile[:-2]) & (profile[1:-1] >= profile[2:])
    if np.count_nonzero(peaks & (profile[1:-1] >= .3 * profile.max())) < 3:
        return 0.0, None
    signal = profile - profile.mean()
    energy = float(signal @ signal)
    if energy <= 1e-8:
        return 0.0, None
    acf = np.correlate(signal, signal, "full")[len(signal)-1:] / energy
    candidates = [lag for lag in range(4, len(signal)//3 + 1)
                  if acf[lag] >= .28 and acf[lag] > acf[lag-1] and acf[lag] >= acf[lag+1]
                  and acf[2*lag] >= .12]
    if not candidates:
        return 0.0, None
    period = max(candidates, key=lambda lag: acf[lag])
    return float(acf[period]), period


def structural_profile(luma: NDArray[np.float64], visible: NDArray[np.bool_]) -> dict[str, Any]:
    """Estimate structure on the descriptor sample without segmenting objects."""
    h, w = luma.shape
    if min(h, w) < 3:
        return {"available": False}
    tl, tc, tr = luma[:-2, :-2], luma[:-2, 1:-1], luma[:-2, 2:]
    ml, mr = luma[1:-1, :-2], luma[1:-1, 2:]
    bl, bc, br = luma[2:, :-2], luma[2:, 1:-1], luma[2:, 2:]
    valid = np.ones((h-2, w-2), dtype=bool)
    for row in range(3):
        for col in range(3):
            valid &= visible[row:row+h-2, col:col+w-2]
    if not valid.any():
        return {"available": False}
    gx = (tr + 2*mr + br - tl - 2*ml - bl) / 4
    gy = (bl + 2*bc + br - tl - 2*tc - tr) / 4
    magnitude = np.hypot(gx, gy) * valid
    edges = magnitude >= EDGE_THRESHOLD
    count = int(edges.sum())
    histogram = np.zeros(4)
    if count:
        # Sobel gives the gradient normal. Rotate 90 degrees to describe its
        # undirected tangent; in image space a positive slope descends.
        angle = (np.degrees(np.arctan2(gy[edges], gx[edges])) + 90) % 180
        bins = ((angle + 22.5) // 45).astype(int) % 4
        histogram = np.bincount(bins, weights=magnitude[edges], minlength=4)
        histogram /= histogram.sum()
    best = int(histogram.argmax())
    dominant = (None if count < 12 else ORIENTATIONS[best] if histogram[best] >= .55 else "mixed")
    center = luma[1:-1, 1:-1]
    energy = magnitude + .55 * np.abs(center - np.median(center[valid])) * valid
    total = float(energy.sum())
    x = (np.arange(w-2) + 1.5) / w
    y = (np.arange(h-2) + 1.5) / h
    if total:
        cx = float(energy.sum(axis=0) @ x / total)
        cy = float(energy.sum(axis=1) @ y / total)
    else:
        cx = cy = .5
    regions = []
    for row in range(3):
        for col in range(3):
            section = np.ix_((y >= row/3) & (y < (row+1)/3), (x >= col/3) & (x < (col+1)/3))
            area = valid[section]
            if area.size and area.mean() >= .5:
                density = float(edges[section].sum() / area.sum())
                share = float(energy[section].sum() / total) if total else 0.0
                regions.append({"row": row, "column": col, "activity_share": share,
                                "edge_density": density, "clear": density <= .08 and share < .10})
    repeat_x, period_x = _periodicity(np.mean(np.abs(gx) * valid, axis=0))
    repeat_y, period_y = _periodicity(np.mean(np.abs(gy) * valid, axis=1))
    modularity = (repeat_x * repeat_y) ** .5
    openness = sum(region["clear"] for region in regions) / len(regions) if regions else 0.0
    asymmetry = min(1.0, 2 * max(abs(cx-.5), abs(cy-.5)))
    edge_density = count / int(valid.sum())
    axial = float(histogram[0] + histogram[2])
    diagonal = float(histogram[1] + histogram[3])
    evidence = min(1.0, count / 12)
    tendencies = {
        "central": 1 - asymmetry, "horizontal": float(histogram[0]), "vertical": float(histogram[2]),
        "asymmetric": asymmetry, "diagonal": diagonal,
        "modular": modularity, "organic": evidence * (1 - histogram.max()) * (1 - modularity),
        "contemplative": openness * (1 - min(1.0, 4*edge_density)),
    }
    return {
        "available": True, "orientation": dominant, "orientation_histogram": dict(zip(ORIENTATIONS, histogram.tolist())),
        "edge_samples": count, "edge_density": edge_density, "axial_fraction": axial,
        "mass_center": {"x": cx, "y": cy} if total else None,
        "left_activity": float(energy[:, x < .5].sum() / total) if total else None,
        "top_activity": float(energy[y < .5].sum() / total) if total else None,
        "focal_region": max(regions, key=lambda region: region["activity_share"]) if total and regions else None,
        "regions": regions, "openness": openness, "repeat_x": repeat_x, "repeat_y": repeat_y,
        "period_x_px": period_x, "period_y_px": period_y, "modularity": modularity,
        "density_range": (max(r["edge_density"] for r in regions) - min(r["edge_density"] for r in regions))
        if regions else 0.0, "tendencies": tendencies,
    }


def describe_reference(
    sample: Image.Image, palette: list[dict[str, Any]], diversity: float
) -> dict[str, Any]:
    """Describe visible content on a bounded RGB/RGBA sample in sRGB."""
    visible = visible_pixels(sample)
    if not visible.any():
        return {"available": False}

    rgb = np.asarray(sample, dtype=np.float64)[..., :3][visible]
    luma = np.asarray(sample.convert("L"), dtype=np.float64) / 255
    values = luma[visible]
    brightest = rgb.max(axis=1)
    saturation = np.divide(
        brightest - rgb.min(axis=1), brightest, out=np.zeros_like(brightest), where=brightest > 0
    )
    dx, dy, eligible = _gradient(luma, visible)
    strength = np.hypot(dx, dy)
    edges = eligible & (strength >= EDGE_THRESHOLD)
    edge_count = int(edges.sum())
    eligible_count = int(eligible.sum())
    density = edge_count / eligible_count if eligible_count else 0.0

    centers = np.asarray([item["rgb"] for item in palette], dtype=np.float64)
    indices = np.zeros(visible.shape, dtype=np.intp)
    indices[visible] = ((rgb[:, None, :] - centers) ** 2).sum(axis=2).argmin(axis=1)
    cells = _spatial_cells(luma, visible, indices, edges, eligible, len(palette))

    focal_point = None
    axial_fraction = None
    if edge_count:
        row, column = np.nonzero(edges)
        weights = strength[edges]
        focal_point = {
            "x": float(np.average(column + 0.5, weights=weights) / sample.width),
            "y": float(np.average(row + 0.5, weights=weights) / sample.height),
        }
        axial = np.minimum(dx, dy) <= 0.25 * np.maximum(dx, dy)
        axial_fraction = float(axial[edges].mean())

    return {
        "available": True,
        "visible_fraction": float(visible.mean()),
        "mean_luma": float(values.mean()),
        "global_contrast": float(values.std()),
        "mean_saturation": float(saturation.mean()),
        "dark_fraction": float((values <= 1 / 3).mean()),
        "light_fraction": float((values >= 2 / 3).mean()),
        "edge_density": density,
        "complexity": (diversity + density) / 2,
        "left_right_symmetry": _symmetry(luma, visible, axis=1),
        "top_bottom_symmetry": _symmetry(luma, visible, axis=0),
        "axis_aligned_edge_fraction": axial_fraction,
        "focal_point": focal_point,
        "spatial_cells": cells,
        "structure": structural_profile(luma, visible),
    }
