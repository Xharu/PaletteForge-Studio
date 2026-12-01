"""In-memory repository for artworks, palettes, filtering, and pagination."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from app.config import ARTWORKS_CSV, CACHE_DIR, PALETTES_JSON
from app.contrast import evaluate_palette_contrast


def _clean_optional_str(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    return text if text and text.lower() != "nan" else None


def _clean_optional_int(value: Any) -> int | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


class ArtworkRepository:
    """Read-only in-memory index of CC0 artworks and extracted 5-color palettes."""

    def __init__(
        self,
        artworks: list[dict[str, Any]],
        palettes_by_id: dict[int, dict[str, Any]],
        cache_dir: Path = CACHE_DIR,
    ) -> None:
        self._artworks: list[dict[str, Any]] = sorted(artworks, key=lambda a: int(a["id"]))
        self._artworks_by_id: dict[int, dict[str, Any]] = {
            int(a["id"]): a for a in self._artworks
        }
        self._palettes_by_id: dict[int, dict[str, Any]] = palettes_by_id
        self.cache_dir: Path = Path(cache_dir)

        for art in self._artworks:
            pal_entry = self._palettes_by_id.get(int(art["id"]))
            if pal_entry and pal_entry.get("palette"):
                eval_res = evaluate_palette_contrast(pal_entry["palette"])
                art["wcag_accessible"] = bool(eval_res["accessible"])
                art["max_contrast_ratio"] = float(eval_res["max_ratio"])
            else:
                art["wcag_accessible"] = False
                art["max_contrast_ratio"] = 0.0

    @classmethod
    def from_files(
        cls,
        artworks_csv: Path = ARTWORKS_CSV,
        palettes_json: Path = PALETTES_JSON,
        cache_dir: Path = CACHE_DIR,
    ) -> ArtworkRepository:
        """Load artworks CSV and palettes JSON once into memory."""
        if not Path(artworks_csv).exists():
            raise FileNotFoundError(f"Missing artworks dataset: {artworks_csv}")
        if not Path(palettes_json).exists():
            raise FileNotFoundError(f"Missing palettes dataset: {palettes_json}")

        df = pd.read_csv(artworks_csv, encoding="utf-8")
        artworks: list[dict[str, Any]] = []
        for row in df.to_dict(orient="records"):
            art_id = int(row["id"])
            artist = _clean_optional_str(row.get("artist")) or "Unknown"
            license_val = _clean_optional_str(row.get("share_license_status")) or "CC0"
            artworks.append(
                {
                    "id": art_id,
                    "accession_number": str(row.get("accession_number") or ""),
                    "title": str(row.get("title") or "Untitled"),
                    "artist": artist,
                    "creation_date_earliest": _clean_optional_int(
                        row.get("creation_date_earliest")
                    ),
                    "department": _clean_optional_str(row.get("department")),
                    "culture": _clean_optional_str(row.get("culture")),
                    "share_license_status": license_val,
                    "license": license_val,
                }
            )

        raw_palettes = json.loads(Path(palettes_json).read_text(encoding="utf-8"))
        palettes_by_id = {int(entry["id"]): entry for entry in raw_palettes}
        return cls(artworks=artworks, palettes_by_id=palettes_by_id, cache_dir=cache_dir)

    def list_artworks(
        self,
        page: int = 1,
        limit: int = 20,
        department: str | None = None,
        accessibility: str | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        """Return stably ordered (by id) paginated artworks and filtered total count."""
        filtered = self._artworks
        if department is not None:
            needle = department.strip().lower()
            if needle:
                filtered = [
                    a
                    for a in filtered
                    if (a.get("department") or "").strip().lower() == needle
                ]

        if accessibility is not None:
            acc_mode = accessibility.strip().lower()
            if acc_mode in ("compatible", "strict"):
                filtered = [a for a in filtered if bool(a.get("wcag_accessible"))]
            elif acc_mode in ("flexible", "incompatible"):
                filtered = [a for a in filtered if not bool(a.get("wcag_accessible"))]

        total = len(filtered)
        start = (page - 1) * limit
        if start >= total:
            return [], total
        return filtered[start : start + limit], total

    def get_artwork(self, artwork_id: int) -> dict[str, Any] | None:
        """Return artwork metadata dict or None."""
        return self._artworks_by_id.get(int(artwork_id))

    def get_palette(self, artwork_id: int) -> dict[str, Any] | None:
        """Return palette entry dict or None."""
        return self._palettes_by_id.get(int(artwork_id))

    def get_cached_image_path(self, artwork_id: int) -> Path:
        """Return expected local JPEG cache path for an artwork."""
        return self.cache_dir / f"{int(artwork_id)}.jpg"
