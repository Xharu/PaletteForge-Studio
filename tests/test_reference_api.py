"""HTTP contract and resource limits for private references."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
import struct
from threading import Event
from zipfile import ZipFile

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app import reference_api, reference_upload
from app.art_directions import ART_DIRECTIONS
from app.main import app
from scripts.generate_guided_evidence import synthetic_reference


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as transport:
        yield transport


@pytest.fixture(scope="module")
def grid():
    return synthetic_reference("grid")


def _post(client, kind, data, **options):
    return client.post(f"/v1/reference/{kind}", files={"image": ("private-name.bin", data)},
                       data={"options": json.dumps(options)} if options else None)


def _error(response, status, code):
    assert response.status_code == status, response.text
    assert response.headers["Cache-Control"] == "no-store"
    assert response.json()["error"]["code"] == code
    assert set(response.json()["error"]) == {"code", "message", "details"}


@pytest.mark.parametrize("encoding", ["PNG", "JPEG", "WEBP"])
def test_multipart_analyzes_real_formats_without_private_metadata(client, grid, encoding):
    stream = BytesIO()
    with Image.open(BytesIO(grid)) as image:
        image.convert("RGB").save(stream, format=encoding)
    data = stream.getvalue()
    response = _post(client, "analyze", data)
    assert response.status_code == 200, response.text
    assert response.headers["Cache-Control"] == "no-store"
    analysis = response.json()
    assert analysis["sha256"] == sha256(data).hexdigest()
    assert analysis["format"] == encoding
    assert len(analysis["palette"]) == 5
    assert set(analysis["roles"]) == {"dark", "light", "accent"}
    assert len(analysis["features"]) == 38
    assert analysis["processing_ms"] >= 0 and analysis["original_dimensions"]
    assert analysis["contrast"]["aa_pairs"] and analysis["visual"]
    assert {row["theme"] for row in analysis["recommendation"]["ranking"]} == set(ART_DIRECTIONS)
    assert "private-name" not in response.text and "exif" not in analysis


@pytest.mark.parametrize(("sample", "status", "code"), [
    (b"\x89PNG\r\n\x1a\nnot an image", 422, "INVALID_REFERENCE_IMAGE"),
    (b"<svg xmlns='http://www.w3.org/2000/svg'/>", 415, "UNSUPPORTED_REFERENCE_FORMAT"),
    (b"%PDF-1.7", 415, "UNSUPPORTED_REFERENCE_FORMAT"),
])
def test_actual_image_format_is_required(client, sample, status, code):
    _error(_post(client, "analyze", sample), status, code)


def test_enforces_dimensions_and_rejects_animated_images(client, grid):
    oversized = grid[:16] + struct.pack(">II", 4001, 3000) + grid[24:]
    _error(_post(client, "analyze", oversized), 413, "REFERENCE_TOO_LARGE")
    animated = BytesIO()
    with Image.open(BytesIO(grid)) as image:
        image.save(animated, format="PNG", save_all=True, append_images=[Image.new("RGB", image.size)])
    _error(_post(client, "analyze", animated.getvalue()), 415, "UNSUPPORTED_REFERENCE_FORMAT")


def test_multipart_checks_declared_and_actual_lengths(client, grid, monkeypatch):
    body = b'--test\r\nContent-Disposition: form-data; name="image"\r\n\r\n' + grid + b'\r\n--test--\r\n'
    headers = {"Content-Type": "multipart/form-data; boundary=test"}
    assert client.post("/v1/reference/analyze", content=iter((body[:70], body[70:])), headers=headers).is_success
    _error(client.post("/v1/reference/analyze", content=b"", headers={
        **headers, "Content-Length": str(reference_upload.MAX_REQUEST_BYTES + 1),
    }), 413, "REFERENCE_TOO_LARGE")
    with monkeypatch.context() as patch:
        patch.setattr(reference_upload, "MAX_REQUEST_BYTES", len(body) - 1)
        _error(client.post("/v1/reference/analyze", content=iter((body[:70], body[70:])), headers=headers),
               413, "REFERENCE_TOO_LARGE")
    monkeypatch.setattr(reference_upload, "MAX_REFERENCE_BYTES", len(grid) - 1)
    _error(_post(client, "analyze", grid), 413, "REFERENCE_TOO_LARGE")


def test_multipart_rejects_extra_duplicate_and_unfinished_fields(client, grid):
    path = "/v1/reference/analyze"
    for tail in [("image", ("duplicate.png", grid)), ("options", ("options.json", b"{}")),
                 ("url", (None, "https://example.invalid/private.png"))]:
        _error(client.post(path, files=[("image", ("valid.png", grid)), tail]), 422, "INVALID_MULTIPART")
    _error(client.post(path, content=b'--x\r\nContent-Disposition: form-data; name="image"\r\n\r\n'
                       + grid, headers={"Content-Type": "multipart/form-data; boundary=x"}), 422, "INVALID_MULTIPART")


@pytest.mark.parametrize("options", [
    {"features": [0] * 38}, {"palette": ["#FF0000"]}, {"contrast": {"strict": True}},
    {"descriptors": {"symmetry": 1.0}}, {"content": {"url": "https://example.invalid/"}},
    {"theme": "FAKE"}, {"influence": 101}, {"seed": "42"}, {"include_original": "yes"},
])
def test_rejects_untrusted_context_and_invalid_options(client, grid, options):
    _error(_post(client, "theme.png", grid, **options), 422, "INVALID_REFERENCE_OPTIONS")


@pytest.mark.parametrize("direction", ["AUTO", *ART_DIRECTIONS])
def test_png_effective_direction_and_safe_response_headers(client, grid, direction):
    response = _post(client, "theme.png?screen=hud", grid, theme=direction)
    assert response.status_code == 200, response.text[:120]
    assert response.headers["Content-Type"] == "image/png"
    assert response.headers["Content-Disposition"] == 'attachment; filename="paletteforge-reference-hud.png"'
    assert response.headers["X-Reference-SHA256"] == sha256(grid).hexdigest()
    expected = _post(client, "analyze", grid).json()["recommendation"]["recommended"] if direction == "AUTO" else direction
    assert response.headers["X-Art-Direction"] == expected
    assert float(response.headers["X-Contrast-Min"]) >= 4.5
    assert not response.headers["X-Auxiliary-Colors"]
    with Image.open(BytesIO(response.content)) as image:
        assert image.size == (1920, 1080)


def test_levels_influence_custom_content_and_variations_reach_engine(client, grid):
    def render(**options):
        response = _post(client, "theme.png", grid, theme="SYNAPSE", **options)
        assert response.is_success
        return response.content

    hashes = {sha256(render(level=level, influence=85)).digest() for level in ("palette", "style", "composition")}
    assert len(hashes) == 3
    assert render(level="style", influence=5) != render(level="style", influence=85)
    assert render(content={"game_name": "Circuit City"}) != render()
    a = render(level="style", influence=85, variation=True, seed=100)
    assert a == render(level="style", influence=85, variation=True, seed=100)
    assert a != render(level="style", influence=85, variation=True, seed=101)


def test_strict_and_flexible_use_real_palette_contrast(client):
    image = Image.new("RGB", (60, 40))
    for x in range(60):
        image.paste((100 + x // 12 * 7, 100, 100), (x, 0, x + 1, 40))
    buf = BytesIO()
    image.save(buf, format="PNG")
    data = buf.getvalue()
    _error(_post(client, "theme.png", data), 422, "PALETTE_CONTRAST_UNAVAILABLE")
    response = _post(client, "theme.png", data, mode="flexible")
    assert response.is_success and response.headers["X-Generation-Mode"] == "flexible"
    assert response.headers["X-Auxiliary-Colors"]


def test_assets_zip_consent_hash_and_dpi(client, grid):
    digest = sha256(grid).hexdigest()
    response = _post(client, "assets.zip", grid, expected_sha256=digest)
    assert response.is_success and response.headers["Content-Type"] == "application/zip"
    with ZipFile(BytesIO(response.content)) as kit:
        assert kit.testzip() is None
        assert kit.namelist() == ["card.png", "loading.png", "components.png", "manifest.json", "credits.json"]
        manifest = json.loads(kit.read("manifest.json"))
        assert manifest["reference_hash"] == digest and not manifest["original_included"]
        assert manifest["credits"]["license"] is None
        with Image.open(BytesIO(kit.read("card.png"))) as card:
            assert card.size == (512, 768) and card.getchannel("A").getextrema() == (0, 255)
    card_response = _post(client, "assets/card.png", grid)
    assert card_response.is_success and card_response.headers["X-Image-Width"] == "512"
    for path in ("assets.zip", "assets/card.png", "theme.png"):
        _error(_post(client, path, grid, expected_sha256=digest, include_original=True), 422, "REFERENCE_CONSENT_REQUIRED")
    for path in ("poster.png", "print.png"):
        _error(_post(client, path, grid, include_original=True), 422, "REFERENCE_CONSENT_REQUIRED")
        _error(_post(client, path, grid, include_original=True, expected_sha256="0" * 64), 422, "REFERENCE_HASH_MISMATCH")
        safe = _post(client, path, grid, expected_sha256=digest)
        opted = _post(client, path, grid, expected_sha256=digest, include_original=True)
        assert safe.is_success and opted.is_success and safe.content != opted.content
        assert safe.headers["X-Original-Included"] == "false" and opted.headers["X-Original-Included"] == "true"
        with Image.open(BytesIO(opted.content)) as image:
            assert image.size == ((2480, 3508) if path == "print.png" else (1240, 1754))
            if path == "print.png":
                assert image.info["dpi"] == pytest.approx((300, 300), abs=.01)


def test_prediction_is_experimental_and_requests_do_not_share_source(client, grid):
    other = synthetic_reference("curves")
    digest = sha256(grid).hexdigest()
    for data in (grid, other, grid):
        response = _post(client, "predictions", data, expected_sha256=sha256(data).hexdigest())
        assert response.is_success, response.text
        result = response.json()
        assert result["reference_hash"] == sha256(data).hexdigest()
        assert result["experimental"] and result["warnings"] == ["EXPERIMENTAL_OUT_OF_DISTRIBUTION"]
        assert result["model_version"] and result["predicted_department"] and "predicted_year" in result
    _error(_post(client, "predictions", other, expected_sha256=digest), 422, "REFERENCE_HASH_MISMATCH")


def test_concurrency_returns_503_and_slot_recovers(client, grid, monkeypatch):
    entered, release = Event(), Event()
    analyze = reference_api.analyze_reference

    def paused(data):
        entered.set()
        assert release.wait(5)
        return analyze(data)

    monkeypatch.setattr(reference_api, "analyze_reference", paused)
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(_post, client, "analyze", grid)
        try:
            assert entered.wait(5)
            busy = _post(client, "analyze", grid)
            _error(busy, 503, "REFERENCE_BUSY")
            assert busy.headers["Retry-After"] == "3"
        finally:
            release.set()
        assert first.result(timeout=5).is_success
    assert _post(client, "analyze", grid).is_success


def test_catalogue_defaults_and_extra_directions_remain_public(client):
    for path in ("theme.png", "assets/card.png", "assets.zip", "print.png"):
        base = f"/v1/artworks/141168/{path}"
        for theme in ("SYNAPSE", "ELYSIUM"):
            assert client.get(base, params={"variant": theme}).is_success
        assert client.get(base).content == client.get(base, params={"variant": "NOCTURNE"}).content
    paths = client.get("/openapi.json").json()["paths"]
    routes = [path for path in paths if path.startswith("/v1/reference/")]
    assert len(routes) == 7
    for path in routes:
        operation = paths[path]["post"]
        assert "multipart/form-data" in operation["requestBody"]["content"]
        assert {"413", "415", "422", "500", "503"} <= set(operation["responses"])
