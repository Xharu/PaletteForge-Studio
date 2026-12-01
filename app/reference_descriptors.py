"""Bounded, interpretable diagnostics for a normalized reference sample."""

from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import NDArray
from PIL import Image

MIN_VISIBLE_ALPHA = 128
EDGE_THRESHOLD = 0.12
GRID_SIZE = 3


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
    }
