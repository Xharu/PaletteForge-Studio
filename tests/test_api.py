"""API contract and integration tests for Palette Forge Studio using FastAPI TestClient."""

from __future__ import annotations

import io
import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


@pytest.fixture(scope="module")
def api_client() -> TestClient:
    """Provide a TestClient running FastAPI lifespan once against local artifacts."""
    with TestClient(app) as client:
        yield client


def test_list_artworks_ok(api_client: TestClient) -> None:
    resp = api_client.get("/v1/artworks")
    assert resp.status_code == 200
    data = resp.json()
    assert set(data.keys()) == {"items", "page", "limit", "total"}
    assert data["page"] == 1
    assert data["limit"] == 20
    assert data["total"] >= 150
    assert len(data["items"]) == 20
    ids = [item["id"] for item in data["items"]]
    assert ids == sorted(ids)


def test_list_pagination_envelope_and_out_of_range(api_client: TestClient) -> None:
    p1 = api_client.get("/v1/artworks?page=1&limit=5").json()
    p2 = api_client.get("/v1/artworks?page=2&limit=5").json()
    assert len(p1["items"]) == 5
    assert len(p2["items"]) == 5
    assert {x["id"] for x in p1["items"]}.isdisjoint({x["id"] for x in p2["items"]})

    oob = api_client.get("/v1/artworks?page=9999&limit=20")
    assert oob.status_code == 200
    oob_data = oob.json()
    assert oob_data["items"] == []
    assert oob_data["total"] == p1["total"]


def test_list_department_filter_case_insensitive_and_trim(api_client: TestClient) -> None:
    resp = api_client.get("/v1/artworks?department=%20european%20painting%20and%20sculpture%20&limit=10")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] > 0
    assert all(
        item["department"].lower() == "european painting and sculpture"
        for item in data["items"]
    )


def test_list_invalid_limit_422(api_client: TestClient) -> None:
    resp = api_client.get("/v1/artworks?limit=51")
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"]["code"] == "INVALID_INPUT"
    assert isinstance(body["error"]["details"], list)


def test_palette_json_ok(api_client: TestClient) -> None:
    resp = api_client.get("/v1/artworks/112626/palette")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == 112626
    assert data["license"] == "CC0"
    assert len(data["palette"]) == 5
    assert set(data["roles"].keys()) == {"dark", "light", "accent"}


def test_palette_png_is_image(api_client: TestClient) -> None:
    resp = api_client.get("/v1/artworks/112626/palette.png")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("image/png")
    img = Image.open(io.BytesIO(resp.content))
    assert img.format == "PNG"
    assert img.size == (1240, 1754)


def test_palette_png_cache_unavailable_returns_503(
    api_client: TestClient, tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(app.state.repo, "cache_dir", tmp_path)
    resp = api_client.get("/v1/artworks/112626/palette.png")
    assert resp.status_code == 503
    body = resp.json()
    assert body["error"]["code"] == "CACHE_UNAVAILABLE"


@pytest.mark.parametrize("screen", ["title", "hud"])
def test_theme_png_is_image(api_client: TestClient, screen: str) -> None:
    resp = api_client.get(f"/v1/artworks/112626/theme.png?screen={screen}")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("image/png")
    img = Image.open(io.BytesIO(resp.content))
    assert img.format == "PNG"
    assert img.size == (1920, 1080)


def test_theme_png_invalid_screen_422(api_client: TestClient) -> None:
    resp = api_client.get("/v1/artworks/112626/theme.png?screen=invalid")
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "INVALID_INPUT"


def test_theme_png_incompatible_palette_returns_422(
    api_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    low_contrast = {
        "id": 112626,
        "palette": [
            {"hex": "#707070", "rgb": [112, 112, 112], "share": 0.2},
            {"hex": "#767676", "rgb": [118, 118, 118], "share": 0.2},
            {"hex": "#7C7C7C", "rgb": [124, 124, 124], "share": 0.2},
            {"hex": "#828282", "rgb": [130, 130, 130], "share": 0.2},
            {"hex": "#888888", "rgb": [136, 136, 136], "share": 0.2},
        ],
        "roles": {"dark": "#707070", "light": "#888888", "accent": "#7C7C7C"},
    }
    monkeypatch.setitem(app.state.repo._palettes_by_id, 112626, low_contrast)
    resp = api_client.get("/v1/artworks/112626/theme.png?screen=title")
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "PALETTE_CONTRAST_UNAVAILABLE"


def test_unknown_artwork_404_standard(api_client: TestClient) -> None:
    resp = api_client.get("/v1/artworks/999999999/palette")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "ARTWORK_NOT_FOUND"
    assert "999999999" in body["error"]["message"]
    assert body["error"]["details"] is None


def test_prediction_ok_and_permutation_invariance(api_client: TestClient) -> None:
    payload = {
        "colors": ["#C8C5BB", "#BE9884", "#94A1A2", "#3B4A5F", "#6E787D"],
        "shares": [0.25, 0.22, 0.21, 0.19, 0.13],
    }
    resp1 = api_client.post("/v1/predictions", json=payload)
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert isinstance(data1["predicted_year"], float)
    assert isinstance(data1["predicted_department"], str)
    assert abs(sum(data1["department_probabilities"].values()) - 1.0) < 0.01
    assert "RandomForestRegressor" in data1["model_version"]
    assert "LogisticRegression" in data1["model_version"]

    # Reversed order must canonicalize identically before feature extraction
    payload_rev = {
        "colors": list(reversed(payload["colors"])),
        "shares": list(reversed(payload["shares"])),
    }
    resp2 = api_client.post("/v1/predictions", json=payload_rev)
    assert resp2.status_code == 200
    assert resp2.json() == data1


def test_prediction_invalid_color_422(api_client: TestClient) -> None:
    payload = {
        "colors": ["#C8C5BB", "#BE9884", "NOT_HEX", "#3B4A5F", "#6E787D"],
        "shares": [0.25, 0.22, 0.21, 0.19, 0.13],
    }
    resp = api_client.post("/v1/predictions", json=payload)
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"]["code"] == "INVALID_INPUT"
    assert any(d["field"] == "colors.2" for d in body["error"]["details"])


@pytest.mark.parametrize(
    "raw_body",
    [
        '{"colors":["#C8C5BB","#BE9884","#94A1A2","#3B4A5F","#6E787D"],"shares":[true,0.25,0.25,0.25,0.25]}',
        '{"colors":["#C8C5BB","#BE9884","#94A1A2","#3B4A5F","#6E787D"],"shares":[0.5,0.2,0.1,0.1,0.1]}'.replace("0.5", "NaN"),
        json.dumps(
            {
                "colors": ["#C8C5BB", "#BE9884", "#94A1A2", "#3B4A5F", "#6E787D"],
                "shares": [0.4, 0.4, 0.4, 0.1, 0.1],
            }
        ),
        json.dumps(
            {
                "colors": ["#C8C5BB", "#BE9884", "#94A1A2", "#3B4A5F", "#6E787D"],
                "shares": [-0.1, 0.4, 0.3, 0.2, 0.2],
            }
        ),
    ],
)
def test_prediction_invalid_shares_422(api_client: TestClient, raw_body: str) -> None:
    resp = api_client.post(
        "/v1/predictions",
        content=raw_body,
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "INVALID_INPUT"


def test_openapi_docs_and_five_mandatory_routes(api_client: TestClient) -> None:
    docs_resp = api_client.get("/docs")
    assert docs_resp.status_code == 200

    schema = api_client.get("/openapi.json").json()
    expected_paths = {
        "/v1/artworks",
        "/v1/artworks/{artwork_id}/palette",
        "/v1/artworks/{artwork_id}/palette.png",
        "/v1/artworks/{artwork_id}/theme.png",
        "/v1/predictions",
    }
    optional_asset_paths = {
        "/v1/artworks/{artwork_id}/assets/{kind}.png",
        "/v1/artworks/{artwork_id}/assets.zip",
        "/v1/artworks/{artwork_id}/contrast",
    }
    schema_paths = set(schema["paths"].keys())
    assert expected_paths.issubset(schema_paths)
    assert optional_asset_paths.issubset(schema_paths)
    assert "image/png" in schema["paths"]["/v1/artworks/{artwork_id}/palette.png"]["get"]["responses"]["200"]["content"]
    assert "image/png" in schema["paths"]["/v1/artworks/{artwork_id}/theme.png"]["get"]["responses"]["200"]["content"]
    assert "image/png" in schema["paths"]["/v1/artworks/{artwork_id}/print.png"]["get"]["responses"]["200"]["content"]


def test_print_png_endpoint_returns_a4_300dpi(api_client: TestClient) -> None:
    resp = api_client.get("/v1/artworks/112626/print.png?variant=NOCTURNE")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/png"
    with Image.open(io.BytesIO(resp.content)) as img:
        assert img.size == (2480, 3508)
        dpi_x, dpi_y = img.info.get("dpi", (0, 0))
        assert abs(dpi_x - 300.0) < 1.0
        assert abs(dpi_y - 300.0) < 1.0


def test_print_png_unknown_artwork_404(api_client: TestClient) -> None:
    resp = api_client.get("/v1/artworks/999999999/print.png")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "ARTWORK_NOT_FOUND"


def test_artworks_accessibility_filter_and_creative_mode_endpoints(api_client: TestClient) -> None:
    comp = api_client.get("/v1/artworks?accessibility=compatible&limit=10")
    flex = api_client.get("/v1/artworks?accessibility=flexible&limit=10")
    assert comp.status_code == 200
    assert flex.status_code == 200
    assert comp.json()["total"] == 240
    assert flex.json()["total"] == 160

    # Strict mode rejects CMA 92844 (3.39:1 < 4.5:1)
    strict_resp = api_client.get("/v1/artworks/92844/theme.png?screen=title&variant=NOCTURNE")
    assert strict_resp.status_code == 422
    assert strict_resp.json()["error"]["code"] == "PALETTE_CONTRAST_UNAVAILABLE"

    # Flexible mode succeeds for CMA 92844
    flex_theme = api_client.get("/v1/artworks/92844/theme.png?screen=title&variant=NOCTURNE&mode=flexible")
    assert flex_theme.status_code == 200
    assert flex_theme.headers["content-type"] == "image/png"

    flex_card = api_client.get("/v1/artworks/92844/assets/card.png?variant=ATLAS&mode=flexible")
    assert flex_card.status_code == 200
    assert flex_card.headers["content-type"] == "image/png"

    flex_zip = api_client.get("/v1/artworks/92844/assets.zip?variant=ORBIT&mode=flexible")
    assert flex_zip.status_code == 200
    assert "flexible_kit.zip" in flex_zip.headers.get("content-disposition", "")

    invalid_mode = api_client.get("/v1/artworks/112626/theme.png?mode=invalid")
    assert invalid_mode.status_code == 422
    assert invalid_mode.json()["error"]["code"] == "INVALID_INPUT"
