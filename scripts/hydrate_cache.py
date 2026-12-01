"""Rehydrate missing local image cache from verified artworks.csv metadata."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

from app.config import ARTWORKS_CSV, CACHE_DIR, MAX_WORKERS
from scripts.collect import download_batch, is_valid_cached_image


def hydrate_cache(
    artworks_csv: Path = ARTWORKS_CSV,
    cache_dir: Path = CACHE_DIR,
    max_workers: int = MAX_WORKERS,
) -> dict[str, Any]:
    """Download only missing or invalid cached images listed in artworks.csv."""
    if not artworks_csv.exists():
        raise FileNotFoundError(f"Artworks metadata not found: {artworks_csv}")

    df = pd.read_csv(artworks_csv, encoding="utf-8")
    missing_rows: list[dict[str, Any]] = []
    already_cached = 0

    for row in df.to_dict(orient="records"):
        artwork_id = int(row["id"])
        if is_valid_cached_image(cache_dir / f"{artwork_id}.jpg"):
            already_cached += 1
        else:
            missing_rows.append({"id": artwork_id, "image_url": str(row["image_url"])})

    if not missing_rows:
        return {
            "total_artworks": len(df),
            "already_cached": already_cached,
            "downloaded": 0,
            "failed": 0,
            "failures": [],
        }

    _, failures, stats = download_batch(
        missing_rows,
        cache_dir=cache_dir,
        max_workers=max_workers,
    )
    return {
        "total_artworks": len(df),
        "already_cached": already_cached,
        "downloaded": stats.get("downloaded", 0),
        "failed": stats.get("failed", 0),
        "failures": failures,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for cache rehydration."""
    parser = argparse.ArgumentParser(description="Rehydrate missing artwork images from CSV.")
    parser.add_argument("--artworks-csv", type=Path, default=ARTWORKS_CSV)
    parser.add_argument("--cache-dir", type=Path, default=CACHE_DIR)
    parser.add_argument("--max-workers", type=int, default=MAX_WORKERS)
    args = parser.parse_args(argv)

    summary = hydrate_cache(
        artworks_csv=args.artworks_csv,
        cache_dir=args.cache_dir,
        max_workers=args.max_workers,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
