"""Unit tests for Streamlit Studio HTTP client and presentation logic."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
import requests

from studio.client import ApiClientError, PaletteForgeClient
from studio.presentation import (
    build_contrast_matrix,
    format_artwork_label,
    get_thumbnail_path,
    validate_custom_palette_input,
)
from studio.styles import render_gallery_thumbnail_html


def _mock_response(
    status_code: int = 200,
    *,
    json_data: dict | None = None,
    content: bytes = b"",
) -> MagicMock:
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status_code
    resp.content = content
    if json_data is not None:
        resp.json.return_value = json_data
    else:
        resp.json.side_effect = ValueError("No JSON body")
    return resp


def test_client_list_artworks_and_department_filter() -> None:
    session = MagicMock(spec=requests.Session)
    session.request.return_value = _mock_response(
        200,
        json_data={"items": [{"id": 112626}], "page": 2, "limit": 12, "total": 40},
    )
    client = PaletteForgeClient(base_url="http://127.0.0.1:8000/", session=session)

    result = client.list_artworks(page=2, limit=12, department=" European Painting ")

    assert result["total"] == 40
    session.request.assert_called_once()
    _, kwargs = session.request.call_args
    assert kwargs["method"] == "GET"
    assert kwargs["url"] == "http://127.0.0.1:8000/v1/artworks"
    assert kwargs["params"] == {
        "page": 2,
        "limit": 12,
        "department": "European Painting",
    }


def test_client_binary_endpoints_return_bytes() -> None:
    session = MagicMock(spec=requests.Session)
    session.request.side_effect = [
        _mock_response(200, content=b"\x89PNGposter"),
        _mock_response(200, content=b"\x89PNGtheme"),
        _mock_response(200, content=b"\x89PNGcard"),
        _mock_response(200, content=b"PK\x03\x04zip"),
    ]
    client = PaletteForgeClient(session=session)

    assert client.get_poster_png(112626) == b"\x89PNGposter"
    assert client.get_theme_png(112626, screen="hud", variant="ATLAS") == b"\x89PNGtheme"
    assert client.get_asset_png(112626, kind="card", variant="ORBIT") == b"\x89PNGcard"
    assert client.get_assets_zip(112626, variant="NOCTURNE") == b"PK\x03\x04zip"


def test_client_predict_posts_json() -> None:
    session = MagicMock(spec=requests.Session)
    session.request.return_value = _mock_response(
        200,
        json_data={
            "predicted_year": 1650.0,
            "predicted_department": "European Painting and Sculpture",
            "department_probabilities": {"European Painting and Sculpture": 0.65},
            "model_version": "rf+logreg",
        },
    )
    client = PaletteForgeClient(session=session)
    colors = ["#111111", "#222222", "#333333", "#444444", "#555555"]
    shares = [0.3, 0.25, 0.2, 0.15, 0.1]

    res = client.predict(colors, shares)

    assert res["predicted_year"] == 1650.0
    _, kwargs = session.request.call_args
    assert kwargs["method"] == "POST"
    assert kwargs["json"] == {"colors": colors, "shares": shares}


@pytest.mark.parametrize(
    ("status_code", "code", "details"),
    [
        (404, "ARTWORK_NOT_FOUND", None),
        (
            422,
            "INVALID_INPUT",
            [{"field": "colors.2", "message": "Color must match #RRGGBB"}],
        ),
        (422, "PALETTE_CONTRAST_UNAVAILABLE", [{"field": "palette", "message": "< 4.5:1"}]),
        (503, "CACHE_UNAVAILABLE", None),
    ],
)
def test_client_parses_unified_http_errors(
    status_code: int,
    code: str,
    details: list[dict[str, str]] | None,
) -> None:
    session = MagicMock(spec=requests.Session)
    session.request.return_value = _mock_response(
        status_code,
        json_data={"error": {"code": code, "message": "Failure", "details": details}},
    )
    client = PaletteForgeClient(session=session)

    with pytest.raises(ApiClientError) as exc_info:
        client.get_artwork_palette(999999)

    assert exc_info.value.status_code == status_code
    assert exc_info.value.code == code
    assert exc_info.value.details == (details or [])


def test_client_handles_connection_and_timeout_errors() -> None:
    session = MagicMock(spec=requests.Session)
    session.request.side_effect = requests.ConnectionError("refused")
    client = PaletteForgeClient(session=session)

    with pytest.raises(ApiClientError) as conn_exc:
        client.check_connection()
    assert conn_exc.value.code == "CONNECTION_ERROR"

    session.request.side_effect = requests.Timeout("timed out")
    with pytest.raises(ApiClientError) as timeout_exc:
        client.check_connection()
    assert timeout_exc.value.code == "TIMEOUT_ERROR"


def test_build_contrast_matrix_from_20_pairs() -> None:
    palette = [
        {"hex": "#101010", "rgb": [16, 16, 16], "share": 0.4},
        {"hex": "#202020", "rgb": [32, 32, 32], "share": 0.2},
        {"hex": "#808080", "rgb": [128, 128, 128], "share": 0.2},
        {"hex": "#D0D0D0", "rgb": [208, 208, 208], "share": 0.1},
        {"hex": "#F5F5F5", "rgb": [245, 245, 245], "share": 0.1},
    ]
    pairs = []
    for bg in palette:
        for fg in palette:
            if bg["hex"] != fg["hex"]:
                passes = {bg["hex"], fg["hex"]} == {"#101010", "#F5F5F5"}
                pairs.append(
                    {
                        "bg": bg["hex"],
                        "fg": fg["hex"],
                        "ratio": 16.5 if passes else 2.1,
                        "passes_aa": passes,
                    }
                )

    hex_list, rows = build_contrast_matrix(palette, pairs)

    assert len(hex_list) == 5
    assert len(rows) == 5
    assert rows[0][0]["is_diagonal"] is True
    assert rows[0][4]["ratio"] == 16.5
    assert rows[0][4]["passes_aa"] is True
    assert rows[1][2]["passes_aa"] is False


def test_validate_custom_palette_input() -> None:
    ok, errs, norm = validate_custom_palette_input(
        ["#aa11bb", "#222222", "#333333", "#444444", "#555555"],
        [0.2, 0.2, 0.2, 0.2, 0.2],
    )
    assert ok is True
    assert errs == []
    assert norm[0] == "#AA11BB"

    bad_ok, bad_errs, _ = validate_custom_palette_input(
        ["not-hex", "#222222", "#333333", "#444444", "#555555"],
        [0.5, 0.5, 0.5, 0.1, 0.1],
    )
    assert bad_ok is False
    assert len(bad_errs) == 2


def test_get_thumbnail_path_and_label(tmp_path: Path) -> None:
    img_file = tmp_path / "112626.jpg"
    img_file.write_bytes(b"fakejpg")

    assert get_thumbnail_path(112626, cache_dir=tmp_path) == img_file
    assert get_thumbnail_path(999999, cache_dir=tmp_path) is None

    long_label = format_artwork_label({"id": 1, "title": "A" * 80})
    assert long_label.startswith("CMA 1 — ")
    assert long_label.endswith("...")


def test_client_get_print_png_and_thumbnail_html(tmp_path: Path) -> None:
    session = MagicMock(spec=requests.Session)
    session.request.return_value = _mock_response(200, content=b"\x89PNGa4print")
    client = PaletteForgeClient(session=session)

    raw = client.get_print_png(141168, variant="ATLAS")
    assert raw == b"\x89PNGa4print"
    _, kwargs = session.request.call_args
    assert kwargs["url"].endswith("/v1/artworks/141168/print.png")
    assert kwargs["params"] == {"variant": "ATLAS"}

    img_file = tmp_path / "141168.jpg"
    img_file.write_bytes(b"jpgbytes")
    html_ok = render_gallery_thumbnail_html(img_file, alt="Alps")
    assert "data:image/jpeg;base64," in html_ok
    assert "pf-thumb-box" in html_ok
    html_missing = render_gallery_thumbnail_html(None, alt="Missing")
    assert "Miniatura no disponible" in html_missing


def test_client_accessibility_and_mode_parameters(monkeypatch: pytest.MonkeyPatch) -> None:
    import importlib
    import studio.client as client_mod

    monkeypatch.setenv("PALETTEFORGE_API_URL", "https://paletteforge-api.onrender.com/")
    reloaded = importlib.reload(client_mod)
    assert reloaded.DEFAULT_API_URL == "https://paletteforge-api.onrender.com"

    session = MagicMock(spec=requests.Session)
    session.request.side_effect = [
        _mock_response(200, json_data={"items": [], "page": 1, "limit": 12, "total": 160}),
        _mock_response(200, content=b"\x89PNGflex"),
        _mock_response(200, content=b"\x89PNGassetflex"),
        _mock_response(200, content=b"PK\x03\x04flexzip"),
    ]
    client = reloaded.PaletteForgeClient(session=session)
    res = client.list_artworks(page=1, limit=12, accessibility="flexible")
    assert res["total"] == 160
    assert session.request.call_args_list[0].kwargs["params"] == {
        "page": 1,
        "limit": 12,
        "accessibility": "flexible",
    }

    assert client.get_theme_png(92844, screen="title", variant="NOCTURNE", mode="flexible") == b"\x89PNGflex"
    assert session.request.call_args_list[1].kwargs["params"]["mode"] == "flexible"

    assert client.get_asset_png(92844, kind="card", variant="ATLAS", mode="flexible") == b"\x89PNGassetflex"
    assert session.request.call_args_list[2].kwargs["params"]["mode"] == "flexible"

    assert client.get_assets_zip(92844, variant="ORBIT", mode="flexible") == b"PK\x03\x04flexzip"
    assert session.request.call_args_list[3].kwargs["params"]["mode"] == "flexible"
