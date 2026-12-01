"""Data collection from the Cleveland Museum of Art Open Access API."""

from __future__ import annotations

import argparse
import io
import ipaddress
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pandas as pd
import requests
from PIL import Image, UnidentifiedImageError

from app.config import CACHE_DIR, DATA_DIR, MAX_WORKERS

CMA_API_URL = "https://openaccess-api.clevelandart.org/api/artworks/"
CMA_FIELDS = (
    "id,accession_number,title,creation_date_earliest,creators,"
    "department,culture,share_license_status,images"
)
ARTWORK_COLUMNS = [
    "id",
    "accession_number",
    "title",
    "artist",
    "creation_date_earliest",
    "department",
    "culture",
    "image_url",
    "share_license_status",
]
CREDIT_COLUMNS = ["id", "title", "artist", "accession_number", "license"]
MAX_IMAGE_BYTES = 25 * 1024 * 1024  # 25 MB safety limit


class AntiBotOrAccessBlockedError(RuntimeError):
    """Raised when an upstream endpoint returns 403 or an anti-bot HTML page."""


@dataclass(frozen=True)
class DownloadResult:
    """Result of validating or downloading an artwork image."""

    artwork_id: int
    status: str  # "cached" | "downloaded" | "failed"
    cache_path: Path | None = None
    error: str | None = None


def is_safe_https_url(url: str) -> bool:
    """Validate that a URL uses HTTPS and does not target localhost or private IPs."""
    if not isinstance(url, str) or not url.strip():
        return False
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or not parsed.netloc:
        return False
    hostname = (parsed.hostname or "").lower()
    if not hostname or hostname in {"localhost", "127.0.0.1", "::1"}:
        return False
    try:
        ip = ipaddress.ip_address(hostname)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False
    except ValueError:
        pass
    return True


def _extract_artist(creators: Any) -> str:
    """Extract primary artist description or return 'Unknown'."""
    if isinstance(creators, list) and creators:
        first = creators[0]
        if isinstance(first, dict):
            desc = str(first.get("description") or "").strip()
            if desc:
                return desc
    return "Unknown"


def _extract_culture(culture: Any) -> str:
    """Normalize culture field; join lists with '; '."""
    if isinstance(culture, list):
        parts = [str(item).strip() for item in culture if str(item).strip()]
        return "; ".join(parts)
    if culture is None:
        return ""
    return str(culture).strip()


def _parse_year(value: Any) -> int | None:
    """Parse nullable integer year."""
    if value is None or value == "":
        return None
    try:
        if pd.isna(value):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def parse_cma_record(record: dict[str, Any]) -> dict[str, Any] | None:
    """Validate and normalize a single CMA API record.

    Returns None if the record is not CC0, lacks a valid HTTPS web image URL,
    or lacks a valid integer id.
    """
    if record.get("share_license_status") != "CC0":
        return None

    artwork_id = record.get("id")
    if artwork_id is None or isinstance(artwork_id, bool):
        return None
    try:
        artwork_id_int = int(artwork_id)
    except (TypeError, ValueError):
        return None

    web_info = (record.get("images") or {}).get("web") or {}
    image_url = str(web_info.get("url") or "").strip()
    if not is_safe_https_url(image_url):
        return None

    return {
        "id": artwork_id_int,
        "accession_number": str(record.get("accession_number") or "").strip(),
        "title": str(record.get("title") or "").strip() or "Untitled",
        "artist": _extract_artist(record.get("creators")),
        "creation_date_earliest": _parse_year(record.get("creation_date_earliest")),
        "department": str(record.get("department") or "").strip() or "Unknown",
        "culture": _extract_culture(record.get("culture")),
        "image_url": image_url,
        "share_license_status": "CC0",
    }


def is_valid_cached_image(path: Path) -> bool:
    """Return True if path exists and Pillow can decode it as an image."""
    if not path.exists() or not path.is_file() or path.stat().st_size == 0:
        return False
    try:
        with Image.open(path) as img:
            img.verify()
        return True
    except (UnidentifiedImageError, OSError, ValueError):
        return False


def _validate_and_save_jpeg(content: bytes, dest_path: Path) -> None:
    """Validate image bytes with Pillow, convert to RGB, and write atomically."""
    if not content:
        raise ValueError("Empty image response")
    if len(content) > MAX_IMAGE_BYTES:
        raise ValueError(f"Image exceeds max size ({len(content)} bytes)")

    with Image.open(io.BytesIO(content)) as img:
        img.load()
        rgb_img = img.convert("RGB")
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest_path.with_suffix(".jpg.tmp")
        rgb_img.save(tmp_path, format="JPEG", quality=92)
        os.replace(tmp_path, dest_path)


def _check_anti_bot_response(response: requests.Response) -> None:
    """Raise AntiBotOrAccessBlockedError on 403 or HTML anti-bot pages."""
    if response.status_code == 403:
        raise AntiBotOrAccessBlockedError(f"HTTP 403 Forbidden from {response.url}")
    content_type = (response.headers.get("Content-Type") or "").lower()
    if "text/html" in content_type:
        raise AntiBotOrAccessBlockedError(
            f"Unexpected HTML response (possible anti-bot) from {response.url}"
        )


def download_or_reuse_image(
    artwork_id: int,
    image_url: str,
    cache_dir: Path,
    session: requests.Session | None = None,
    timeout: int = 30,
    max_retries: int = 2,
) -> DownloadResult:
    """Reuse valid cached image or download, validate, and atomically cache it."""
    dest_path = cache_dir / f"{artwork_id}.jpg"
    if is_valid_cached_image(dest_path):
        return DownloadResult(artwork_id=artwork_id, status="cached", cache_path=dest_path)

    if not is_safe_https_url(image_url):
        return DownloadResult(
            artwork_id=artwork_id, status="failed", error="Invalid or unsafe image URL"
        )

    client = session or requests.Session()
    last_error = "Unknown error"
    for attempt in range(max_retries + 1):
        try:
            resp = client.get(image_url, timeout=timeout, allow_redirects=True)
            _check_anti_bot_response(resp)
            resp.raise_for_status()
            if not is_safe_https_url(resp.url):
                return DownloadResult(
                    artwork_id=artwork_id,
                    status="failed",
                    error="Redirected to unsafe URL",
                )
            _validate_and_save_jpeg(resp.content, dest_path)
            return DownloadResult(
                artwork_id=artwork_id, status="downloaded", cache_path=dest_path
            )
        except AntiBotOrAccessBlockedError as exc:
            return DownloadResult(artwork_id=artwork_id, status="failed", error=str(exc))
        except (requests.RequestException, UnidentifiedImageError, OSError, ValueError) as exc:
            last_error = str(exc)
            if attempt < max_retries:
                time.sleep(0.5 * (attempt + 1))

    return DownloadResult(artwork_id=artwork_id, status="failed", error=last_error)


def fetch_cma_page(
    skip: int,
    limit: int = 100,
    session: requests.Session | None = None,
    timeout: int = 60,
) -> tuple[list[dict[str, Any]], int | None]:
    """Fetch a single paginated page of CC0 paintings from the CMA API."""
    client = session or requests.Session()
    params = {
        "type": "Painting",
        "has_image": 1,
        "cc0": 1,
        "limit": limit,
        "skip": skip,
        "fields": CMA_FIELDS,
    }
    resp = client.get(CMA_API_URL, params=params, timeout=timeout)
    _check_anti_bot_response(resp)
    resp.raise_for_status()
    payload = resp.json()
    data = payload.get("data") or []
    total = (payload.get("info") or {}).get("total")
    return data, total


def download_batch(
    records: list[dict[str, Any]],
    cache_dir: Path,
    max_workers: int = MAX_WORKERS,
    session: requests.Session | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    """Download/validate images concurrently (capped at MAX_WORKERS) and filter valid rows."""
    workers = max(1, min(int(max_workers), MAX_WORKERS))
    cache_dir.mkdir(parents=True, exist_ok=True)
    valid_rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    stats = {"cached": 0, "downloaded": 0, "failed": 0}

    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_map = {
            executor.submit(
                download_or_reuse_image,
                row["id"],
                row["image_url"],
                cache_dir,
                session,
            ): row
            for row in records
        }
        for future in as_completed(future_map):
            row = future_map[future]
            result = future.result()
            stats[result.status] = stats.get(result.status, 0) + 1
            if result.status in {"cached", "downloaded"}:
                valid_rows.append(row)
            else:
                failures.append(
                    {
                        "id": row["id"],
                        "image_url": row["image_url"],
                        "error": result.error or "Unknown error",
                    }
                )

    valid_rows.sort(key=lambda r: r["id"])
    return valid_rows, failures, stats


def build_dataframes(valid_rows: list[dict[str, Any]]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build artworks and creditos_obras DataFrames with exact contract schemas."""
    if not valid_rows:
        artworks_df = pd.DataFrame(columns=ARTWORK_COLUMNS)
        credits_df = pd.DataFrame(columns=CREDIT_COLUMNS)
        return artworks_df, credits_df

    artworks_df = pd.DataFrame(valid_rows)[ARTWORK_COLUMNS].drop_duplicates(subset=["id"])
    artworks_df["id"] = artworks_df["id"].astype(int)
    artworks_df["creation_date_earliest"] = pd.array(
        artworks_df["creation_date_earliest"], dtype="Int64"
    )
    artworks_df = artworks_df.sort_values("id").reset_index(drop=True)

    credits_df = artworks_df[["id", "title", "artist", "accession_number"]].copy()
    credits_df["license"] = "CC0"
    credits_df = credits_df[CREDIT_COLUMNS]
    return artworks_df, credits_df


def save_outputs(
    artworks_df: pd.DataFrame,
    credits_df: pd.DataFrame,
    failures: list[dict[str, Any]],
    output_dir: Path,
) -> tuple[Path, Path, Path]:
    """Persist artworks.csv, creditos_obras.csv, and collection_failures.json atomically."""
    output_dir.mkdir(parents=True, exist_ok=True)
    artworks_path = output_dir / "artworks.csv"
    credits_path = output_dir / "creditos_obras.csv"
    failures_path = output_dir / "collection_failures.json"

    tmp_art = artworks_path.with_suffix(".csv.tmp")
    tmp_cred = credits_path.with_suffix(".csv.tmp")
    tmp_fail = failures_path.with_suffix(".json.tmp")

    artworks_df.to_csv(tmp_art, index=False, encoding="utf-8")
    credits_df.to_csv(tmp_cred, index=False, encoding="utf-8")
    tmp_fail.write_text(json.dumps(failures, indent=2, ensure_ascii=False), encoding="utf-8")

    os.replace(tmp_art, artworks_path)
    os.replace(tmp_cred, credits_path)
    os.replace(tmp_fail, failures_path)
    return artworks_path, credits_path, failures_path


def collect_artworks(
    target: int = 400,
    output_dir: Path = DATA_DIR,
    cache_dir: Path = CACHE_DIR,
    page_size: int = 100,
    max_workers: int = MAX_WORKERS,
    session: requests.Session | None = None,
) -> dict[str, Any]:
    """Paginate CMA API, validate CC0 & images, and persist artworks and credits."""
    client = session or requests.Session()
    seen_ids: set[int] = set()
    valid_rows: list[dict[str, Any]] = []
    all_failures: list[dict[str, Any]] = []
    total_stats = {"cached": 0, "downloaded": 0, "failed": 0, "pages_fetched": 0}
    skip = 0

    while len(valid_rows) < target:
        raw_records, api_total = fetch_cma_page(
            skip=skip, limit=page_size, session=client
        )
        total_stats["pages_fetched"] += 1
        if not raw_records:
            break

        candidates: list[dict[str, Any]] = []
        for rec in raw_records:
            parsed = parse_cma_record(rec)
            if parsed is None or parsed["id"] in seen_ids:
                continue
            seen_ids.add(parsed["id"])
            candidates.append(parsed)

        needed = target - len(valid_rows)
        # Process enough candidates to fill target without excessive over-downloading
        batch_candidates = candidates[:needed]
        remaining_candidates = candidates[needed:]

        if batch_candidates:
            batch_valid, batch_fail, batch_stats = download_batch(
                batch_candidates,
                cache_dir=cache_dir,
                max_workers=max_workers,
                session=client,
            )
            valid_rows.extend(batch_valid)
            all_failures.extend(batch_fail)
            for key in ("cached", "downloaded", "failed"):
                total_stats[key] += batch_stats.get(key, 0)

        # If some failed in the batch and we still have candidates on the same page
        if len(valid_rows) < target and remaining_candidates:
            still_needed = target - len(valid_rows)
            extra_valid, extra_fail, extra_stats = download_batch(
                remaining_candidates[:still_needed],
                cache_dir=cache_dir,
                max_workers=max_workers,
                session=client,
            )
            valid_rows.extend(extra_valid)
            all_failures.extend(extra_fail)
            for key in ("cached", "downloaded", "failed"):
                total_stats[key] += extra_stats.get(key, 0)

        skip += len(raw_records)
        if api_total is not None and skip >= api_total:
            break

    valid_rows = valid_rows[:target]
    artworks_df, credits_df = build_dataframes(valid_rows)
    artworks_path, credits_path, failures_path = save_outputs(
        artworks_df, credits_df, all_failures, output_dir
    )

    years = artworks_df["creation_date_earliest"].dropna()
    dept_counts = artworks_df["department"].value_counts().to_dict()
    return {
        "valid_count": len(artworks_df),
        "credits_count": len(credits_df),
        "failures_count": len(all_failures),
        "stats": total_stats,
        "year_min": int(years.min()) if not years.empty else None,
        "year_max": int(years.max()) if not years.empty else None,
        "non_null_years": int(years.shape[0]),
        "departments": dept_counts,
        "sample_rows": artworks_df.head(3).to_dict(orient="records"),
        "artworks_path": str(artworks_path),
        "credits_path": str(credits_path),
        "failures_path": str(failures_path),
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for artwork collection."""
    parser = argparse.ArgumentParser(description="Collect CC0 paintings from CMA Open Access API.")
    parser.add_argument("--target", type=int, default=400, help="Target number of valid paintings.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DATA_DIR,
        help="Directory for artworks.csv and creditos_obras.csv.",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=CACHE_DIR,
        help="Directory for cached JPEG images.",
    )
    parser.add_argument("--page-size", type=int, default=100, help="API page size.")
    parser.add_argument(
        "--max-workers",
        type=int,
        default=MAX_WORKERS,
        help="Concurrent image download threads (capped at 6).",
    )
    args = parser.parse_args(argv)

    summary = collect_artworks(
        target=args.target,
        output_dir=args.output_dir,
        cache_dir=args.cache_dir,
        page_size=args.page_size,
        max_workers=args.max_workers,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
