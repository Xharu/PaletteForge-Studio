"""Unit tests for data collection, license verification, cache, and hydration."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pandas as pd
import pytest
import requests
from PIL import Image

from scripts import collect, hydrate_cache


def _make_jpeg_bytes(color: tuple[int, int, int] = (120, 80, 40)) -> bytes:
    """Create valid in-memory JPEG bytes for mock responses."""
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color=color).save(buf, format="JPEG")
    return buf.getvalue()


def _make_cma_record(
    artwork_id: int = 101,
    license_status: str = "CC0",
    url: str = "https://openaccess-cdn.clevelandart.org/101/101.jpg",
    creators: list[dict[str, Any]] | None = None,
    culture: Any = "French",
    year: int | None = 1880,
) -> dict[str, Any]:
    """Build a synthetic CMA API record."""
    return {
        "id": artwork_id,
        "accession_number": f"2020.{artwork_id}",
        "title": f"Painting {artwork_id}",
        "creation_date_earliest": year,
        "creators": creators if creators is not None else [{"description": "Artist Name"}],
        "department": "European Painting",
        "culture": culture,
        "share_license_status": license_status,
        "images": {"web": {"url": url}},
    }


def test_parse_cma_record_license_and_normalization() -> None:
    """Verify CC0 enforcement, Unknown artist fallback, and culture list joining."""
    valid = _make_cma_record(
        artwork_id=1,
        creators=[],
        culture=["Italy", "Florence"],
        year=None,
    )
    parsed = collect.parse_cma_record(valid)
    assert parsed is not None
    assert parsed["artist"] == "Unknown"
    assert parsed["culture"] == "Italy; Florence"
    assert parsed["creation_date_earliest"] is None
    assert parsed["share_license_status"] == "CC0"

    non_cc0 = _make_cma_record(artwork_id=2, license_status="Copyrighted")
    assert collect.parse_cma_record(non_cc0) is None

    unsafe_url = _make_cma_record(artwork_id=3, url="http://127.0.0.1/img.jpg")
    assert collect.parse_cma_record(unsafe_url) is None


def test_collect_artworks_pagination_dedupe_and_cache_reuse(tmp_path: Path) -> None:
    """Verify pagination, id deduplication, and cache reuse without redownloading."""
    jpeg_bytes = _make_jpeg_bytes()
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()

    # Pre-populate cache for id=1
    (cache_dir / "1.jpg").write_bytes(jpeg_bytes)

    page_0 = {
        "info": {"total": 4},
        "data": [
            _make_cma_record(artwork_id=1),
            _make_cma_record(artwork_id=2),
            _make_cma_record(artwork_id=2),  # duplicate id
        ],
    }
    page_1 = {
        "info": {"total": 4},
        "data": [
            _make_cma_record(artwork_id=3),
            _make_cma_record(artwork_id=4, license_status="Restricted"),
        ],
    }

    mock_session = MagicMock(spec=requests.Session)
    downloaded_urls: list[str] = []

    def fake_get(url: str, **kwargs: Any) -> MagicMock:
        resp = MagicMock(spec=requests.Response)
        resp.status_code = 200
        resp.url = url
        resp.raise_for_status = MagicMock()
        if url == collect.CMA_API_URL:
            skip = kwargs["params"]["skip"]
            resp.headers = {"Content-Type": "application/json"}
            resp.json.return_value = page_0 if skip == 0 else page_1
        else:
            downloaded_urls.append(url)
            resp.headers = {"Content-Type": "image/jpeg"}
            resp.content = jpeg_bytes
        return resp

    mock_session.get.side_effect = fake_get

    out_dir = tmp_path / "data"
    summary = collect.collect_artworks(
        target=3,
        output_dir=out_dir,
        cache_dir=cache_dir,
        page_size=3,
        max_workers=2,
        session=mock_session,
    )

    assert summary["valid_count"] == 3
    assert summary["credits_count"] == 3
    assert summary["stats"]["cached"] == 1
    assert summary["stats"]["downloaded"] == 2
    assert len(downloaded_urls) == 2

    artworks_df = pd.read_csv(out_dir / "artworks.csv")
    credits_df = pd.read_csv(out_dir / "creditos_obras.csv")
    assert list(artworks_df.columns) == collect.ARTWORK_COLUMNS
    assert list(credits_df.columns) == collect.CREDIT_COLUMNS
    assert list(artworks_df["id"]) == [1, 2, 3]


def test_download_error_and_antibot_handling(tmp_path: Path) -> None:
    """Verify 403/HTML anti-bot and invalid image bytes are recorded as failures."""
    cache_dir = tmp_path / "cache"
    mock_session = MagicMock(spec=requests.Session)

    resp_403 = MagicMock(spec=requests.Response)
    resp_403.status_code = 403
    resp_403.url = "https://example.org/blocked.jpg"
    resp_403.headers = {"Content-Type": "text/html"}
    mock_session.get.return_value = resp_403

    res_403 = collect.download_or_reuse_image(
        artwork_id=99,
        image_url="https://example.org/blocked.jpg",
        cache_dir=cache_dir,
        session=mock_session,
        max_retries=0,
    )
    assert res_403.status == "failed"
    assert "403" in (res_403.error or "")

    resp_bad_img = MagicMock(spec=requests.Response)
    resp_bad_img.status_code = 200
    resp_bad_img.url = "https://example.org/bad.jpg"
    resp_bad_img.headers = {"Content-Type": "image/jpeg"}
    resp_bad_img.content = b"not-an-image"
    resp_bad_img.raise_for_status = MagicMock()
    mock_session.get.return_value = resp_bad_img

    res_bad = collect.download_or_reuse_image(
        artwork_id=100,
        image_url="https://example.org/bad.jpg",
        cache_dir=cache_dir,
        session=mock_session,
        max_retries=0,
    )
    assert res_bad.status == "failed"
    assert not (cache_dir / "100.jpg").exists()


def test_hydrate_cache_only_downloads_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify hydrate_cache skips valid cached files and downloads only missing ones."""
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    jpeg_bytes = _make_jpeg_bytes()
    (cache_dir / "10.jpg").write_bytes(jpeg_bytes)

    artworks_csv = tmp_path / "artworks.csv"
    pd.DataFrame(
        [
            {"id": 10, "image_url": "https://example.org/10.jpg"},
            {"id": 11, "image_url": "https://example.org/11.jpg"},
        ]
    ).to_csv(artworks_csv, index=False)

    called_ids: list[int] = []

    def fake_download_batch(records: list[dict[str, Any]], **kwargs: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
        for r in records:
            called_ids.append(r["id"])
            (cache_dir / f"{r['id']}.jpg").write_bytes(jpeg_bytes)
        return records, [], {"cached": 0, "downloaded": len(records), "failed": 0}

    monkeypatch.setattr(hydrate_cache, "download_batch", fake_download_batch)

    summary = hydrate_cache.hydrate_cache(artworks_csv=artworks_csv, cache_dir=cache_dir)
    assert summary["already_cached"] == 1
    assert summary["downloaded"] == 1
    assert called_ids == [11]
