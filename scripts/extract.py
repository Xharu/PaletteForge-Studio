"""Batch palette and 38-feature extraction with controlled BLAS/OpenMP threads."""

from __future__ import annotations

import os

# Control BLAS/OpenMP threads before importing numpy/scikit-learn
for _env_var in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
):
    os.environ.setdefault(_env_var, "1")

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd
from PIL import Image, UnidentifiedImageError

from app.config import (
    ARTWORKS_CSV,
    CACHE_DIR,
    DATA_DIR,
    K_CLUSTERS,
    PALETTE_WIDTH,
    RANDOM_SEED,
)
from app.contrast import MIN_TEXT_CONTRAST, evaluate_palette_contrast
from app.palette import (
    FEATURE_NAMES,
    DegeneratePaletteError,
    extract_palette_from_image,
)

EXTRACT_VERSION = "1.0"


def _file_sha256(path: Path) -> str:
    """Compute SHA-256 hex digest for a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _atomic_write_text(path: Path, content: str) -> None:
    """Write text atomically using a temporary file and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(content, encoding="utf-8")
    os.replace(tmp_path, path)


def _atomic_write_csv(df: pd.DataFrame, path: Path) -> None:
    """Write DataFrame to UTF-8 CSV atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".csv.tmp")
    df.to_csv(tmp_path, index=False, encoding="utf-8")
    os.replace(tmp_path, path)


def extract_dataset(
    artworks_csv: Path = ARTWORKS_CSV,
    cache_dir: Path = CACHE_DIR,
    output_dir: Path = DATA_DIR,
    limit: int | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Extract 5-color palettes, roles, contrast reports, and 38 features."""
    if not artworks_csv.exists():
        raise FileNotFoundError(f"Artworks CSV not found: {artworks_csv}")

    features_path = output_dir / "features.csv"
    palettes_path = output_dir / "palettes.json"
    failures_path = output_dir / "extraction_failures.json"
    contrast_path = output_dir / "contrast_report.json"
    manifest_path = output_dir / "extract_manifest.json"

    input_hash = _file_sha256(artworks_csv)
    expected_config = {
        "extract_version": EXTRACT_VERSION,
        "artworks_sha256": input_hash,
        "limit": limit,
        "k_clusters": K_CLUSTERS,
        "palette_width": PALETTE_WIDTH,
        "random_state": RANDOM_SEED,
    }

    if (
        not force
        and features_path.exists()
        and palettes_path.exists()
        and contrast_path.exists()
        and manifest_path.exists()
    ):
        existing_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if existing_manifest.get("config") == expected_config:
            summary = dict(existing_manifest["summary"])
            summary["skipped_cached_run"] = True
            return summary

    artworks_df = pd.read_csv(artworks_csv, encoding="utf-8")
    if limit is not None:
        artworks_df = artworks_df.head(limit)

    feature_rows: list[dict[str, Any]] = []
    palette_records: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    accessible_ids: list[int] = []
    incompatible_cases: list[dict[str, Any]] = []

    for row in artworks_df.to_dict(orient="records"):
        artwork_id = int(row["id"])
        img_path = cache_dir / f"{artwork_id}.jpg"
        if not img_path.exists():
            failures.append({"id": artwork_id, "error": f"Missing cached image: {img_path}"})
            continue

        try:
            with Image.open(img_path) as img:
                extracted = extract_palette_from_image(
                    img,
                    k=K_CLUSTERS,
                    width=PALETTE_WIDTH,
                    random_state=RANDOM_SEED,
                )
        except (DegeneratePaletteError, UnidentifiedImageError, OSError, ValueError) as exc:
            failures.append({"id": artwork_id, "error": str(exc)})
            continue

        contrast_eval = evaluate_palette_contrast(
            extracted["palette"], min_ratio=MIN_TEXT_CONTRAST
        )
        if contrast_eval["accessible"]:
            accessible_ids.append(artwork_id)
        else:
            incompatible_cases.append(
                {
                    "id": artwork_id,
                    "max_ratio": contrast_eval["max_ratio"],
                    "best_pair": contrast_eval["best_pair"],
                    "palette_hex": [c["hex"] for c in extracted["palette"]],
                }
            )

        feat_row: dict[str, Any] = {"id": artwork_id}
        feat_row.update(extracted["features"])
        feature_rows.append(feat_row)

        palette_records.append(
            {
                "id": artwork_id,
                "palette": extracted["palette"],
                "roles": extracted["roles"],
            }
        )

    columns = ["id", *FEATURE_NAMES]
    features_df = pd.DataFrame(feature_rows, columns=columns)
    if not features_df.empty:
        features_df["id"] = features_df["id"].astype(int)
        features_df = features_df.sort_values("id").reset_index(drop=True)
    palette_records.sort(key=lambda item: item["id"])

    contrast_report = {
        "total_valid_palettes": len(palette_records),
        "accessible_count": len(accessible_ids),
        "incompatible_count": len(incompatible_cases),
        "min_required_ratio": MIN_TEXT_CONTRAST,
        "incompatible_cases": incompatible_cases,
    }

    summary = {
        "skipped_cached_run": False,
        "processed_artworks": len(artworks_df),
        "valid_palettes": len(palette_records),
        "failures_count": len(failures),
        "feature_columns_count": len(FEATURE_NAMES),
        "accessible_contrast_count": len(accessible_ids),
        "incompatible_contrast_count": len(incompatible_cases),
        "features_path": str(features_path),
        "palettes_path": str(palettes_path),
        "contrast_path": str(contrast_path),
        "failures_path": str(failures_path),
    }

    _atomic_write_csv(features_df, features_path)
    _atomic_write_text(
        palettes_path, json.dumps(palette_records, indent=2, ensure_ascii=False)
    )
    _atomic_write_text(
        failures_path, json.dumps(failures, indent=2, ensure_ascii=False)
    )
    _atomic_write_text(
        contrast_path, json.dumps(contrast_report, indent=2, ensure_ascii=False)
    )
    _atomic_write_text(
        manifest_path,
        json.dumps({"config": expected_config, "summary": summary}, indent=2),
    )

    return summary


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for palette and feature extraction."""
    parser = argparse.ArgumentParser(description="Extract 5-color palettes and 38 features.")
    parser.add_argument("--artworks-csv", type=Path, default=ARTWORKS_CSV)
    parser.add_argument("--cache-dir", type=Path, default=CACHE_DIR)
    parser.add_argument("--output-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--force", action="store_true", help="Recompute even if unchanged.")
    args = parser.parse_args(argv)

    summary = extract_dataset(
        artworks_csv=args.artworks_csv,
        cache_dir=args.cache_dir,
        output_dir=args.output_dir,
        limit=args.limit,
        force=args.force,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
