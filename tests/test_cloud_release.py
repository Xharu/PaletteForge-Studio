"""Validate release controls using synthetic inputs and in-process transports."""

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from threading import Event
from unittest.mock import Mock

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageOps
import pytest
import requests

from app import reference_api
from app.admission import WorkAdmission, cloud_mode, load_reference_token
from app.api_errors import ApiError
from app.direction_render import Frame
from app.generation_context import context_from_reference
from app.guided_print import _mounted_palette_art
from app.main import app
from app.reference_analysis import analyze_reference
from app.render import resolve_render_roles
from scripts.generate_guided_evidence import synthetic_reference
from studio import client as studio_client
from studio import reference as studio_reference

TEST_TOKEN = "release-test-token-only-000000001"


def test_render_environment_requires_service_secret(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.delenv("PALETTEFORGE_REFERENCE_TOKEN", raising=False)
    assert cloud_mode()
    with pytest.raises(RuntimeError, match="PALETTEFORGE_REFERENCE_TOKEN"):
        load_reference_token(required=True)
    monkeypatch.setenv("PALETTEFORGE_REFERENCE_TOKEN", TEST_TOKEN)
    assert load_reference_token(required=True) == TEST_TOKEN.encode()


def test_reference_authorization_precedes_upload_and_keeps_catalogue_public(monkeypatch, caplog):
    monkeypatch.setenv("PALETTEFORGE_CLOUD_MODE", "true")
    monkeypatch.setenv("PALETTEFORGE_REFERENCE_TOKEN", TEST_TOKEN)
    parser = Mock(side_effect=AssertionError("authorization should reject before parsing"))
    monkeypatch.setattr(reference_api, "read_reference_upload", parser)
    with TestClient(app) as client:
        for headers in ({}, {"Authorization": "Basic wrong"}, {"Authorization": "Bearer invalid"},
                        [("Authorization", f"Bearer {TEST_TOKEN}"), ("Authorization", "Bearer different")]):
            response = client.post("/v1/reference/analyze", content=b"synthetic", headers=headers)
            assert response.status_code == 401 and response.headers["WWW-Authenticate"] == "Bearer"
            assert response.headers["Cache-Control"] == "no-store"
            assert TEST_TOKEN not in response.text and TEST_TOKEN not in caplog.text
        assert client.get("/docs").is_success
        assert client.get("/v1/artworks?limit=1").is_success
    parser.assert_not_called()


def test_authorized_budget_rejects_before_upload_and_refills(monkeypatch):
    monkeypatch.setenv("PALETTEFORGE_CLOUD_MODE", "true")
    monkeypatch.setenv("PALETTEFORGE_REFERENCE_TOKEN", TEST_TOKEN)
    seconds = [0.]
    data = synthetic_reference("grid")
    calls = []

    async def receive(_request):
        calls.append(True)
        return data, None

    monkeypatch.setattr(reference_api, "read_reference_upload", receive)
    headers = {"Authorization": f"Bearer {TEST_TOKEN}"}
    with TestClient(app) as client:
        app.state.admission = WorkAdmission(rate_limited=True, clock=lambda: seconds[0])
        for _ in range(6):
            with app.state.admission.claim(4):
                pass
        denied = client.post("/v1/reference/analyze", headers=headers)
        assert denied.status_code == 429 and denied.headers["Retry-After"] == "2"
        assert denied.json()["error"]["code"] == "WORK_BUDGET_EXHAUSTED"
        assert not calls
        seconds[0] += 2
        assert client.post("/v1/reference/analyze", headers=headers).is_success
        assert len(calls) == 1


def test_catalogue_and_private_jobs_share_one_slot_but_metadata_can_respond(monkeypatch):
    from app import main

    entered, release = Event(), Event()
    output = main.render_print_poster

    def hold(*args, **kwargs):
        entered.set()
        assert release.wait(6)
        return output(*args, **kwargs)

    monkeypatch.setattr(main, "render_print_poster", hold)
    with TestClient(app) as client, ThreadPoolExecutor(max_workers=1) as pool:
        active = pool.submit(client.get, "/v1/artworks/141168/print.png")
        try:
            assert entered.wait(5)
            response = client.post("/v1/reference/analyze", files={"image": synthetic_reference("grid")})
            assert response.status_code == 503 and response.json()["error"]["code"] == "REFERENCE_BUSY"
            assert client.get("/v1/artworks/141168/theme.png").status_code == 503
            assert client.get("/v1/artworks?limit=1").is_success
        finally:
            release.set()
        assert active.result(timeout=5).is_success
        assert client.post("/v1/reference/analyze", files={"image": synthetic_reference("grid")}).is_success


def test_admission_slot_releases_after_error_without_queuing():
    admission = WorkAdmission(rate_limited=False)
    with pytest.raises(RuntimeError, match="renderer"):
        with admission.claim(1):
            with pytest.raises(ApiError) as busy:
                with admission.claim(1):
                    pytest.fail("second job started")
            assert busy.value.status_code == 503
            raise RuntimeError("renderer failed")
    with admission.claim(1):
        pass


def test_historical_prediction_body_has_declared_and_actual_limits():
    with TestClient(app) as client:
        path = "/v1/predictions"
        assert client.post(path, headers={"Content-Length": "4097"}).status_code == 413
        assert client.post(path, content=iter((b" " * 2048, b" " * 2049))).status_code == 413
        assert client.post(path, headers={"Content-Length": "invalid"}).status_code == 422
        assert client.post(path, json={"colors": ["#FFFFFF"] * 5, "shares": [.2] * 5}).is_success


def test_cloud_studio_only_sends_token_to_private_paths_on_configured_https(monkeypatch):
    base = "https://studio-api.example.com"
    monkeypatch.setattr(studio_client, "CLOUD_MODE", True)
    monkeypatch.setattr(studio_client, "DEFAULT_API_URL", base)
    monkeypatch.setenv("PALETTEFORGE_REFERENCE_TOKEN", TEST_TOKEN)
    transport = Mock()
    transport.request.return_value.status_code = 200
    transport.request.return_value.json.return_value = {}
    for other in ("https://other.example.com", "http://127.0.0.1:8000"):
        with pytest.raises(studio_client.ApiClientError, match="HTTPS"):
            studio_client.PaletteForgeClient(other, session=transport).check_connection()
    transport.request.assert_not_called()
    client = studio_client.PaletteForgeClient(base, session=transport)
    client.check_connection()
    assert "headers" not in transport.request.call_args.kwargs
    assert not transport.request.call_args.kwargs["allow_redirects"]
    client._reference_request("analyze", b"synthetic")
    sent = transport.request.call_args.kwargs
    assert sent["headers"] == {"Authorization": f"Bearer {TEST_TOKEN}"}
    assert not sent["allow_redirects"]


def test_session_budget_is_bounded_and_recovers(monkeypatch):
    now = [100.]
    state = {}
    monkeypatch.setattr(studio_reference, "CLOUD_MODE", True)
    monkeypatch.setattr(studio_reference, "monotonic", lambda: now[0])
    monkeypatch.setattr(studio_reference.st, "session_state", state)
    warning = Mock()
    monkeypatch.setattr(studio_reference.st, "warning", warning)
    for _ in range(6):
        assert studio_reference._allow_action()
    assert not studio_reference._allow_action()
    warning.assert_called_once()
    now[0] += 60
    assert studio_reference._allow_action()
    assert len(state["reference_action_times"]) == 1


def test_client_reads_retry_after_without_automatic_retry():
    response = requests.Response()
    response.status_code = 429
    response.headers["Retry-After"] = "7"
    transport = Mock()
    transport.request.return_value = response
    caller = studio_client.PaletteForgeClient(session=transport)
    with pytest.raises(studio_client.ApiClientError) as failure:
        caller.check_connection()
    assert failure.value.retry_after == 7
    transport.request.assert_called_once()


@pytest.mark.parametrize("alpha", [False, True])
def test_optimized_poster_mount_matches_previous_raster_pixels(alpha):
    data = synthetic_reference("grid")
    analysis = analyze_reference(data)
    context = context_from_reference(analysis)
    roles = resolve_render_roles(analysis, "strict", None)
    with Image.open(BytesIO(data)) as source:
        image = source.convert("RGBA" if alpha else "RGB")
        if alpha:
            mask = Image.new("L", image.size, 80)
            ImageDraw.Draw(mask).rectangle((50, 50, 140, 140), fill=255)
            image.putalpha(mask)
        frame = Frame(context.theme, roles, (500, 500))
        box = (35, 40, 432, 400)
        _mounted_palette_art(frame, image, box, context)
        shown = ImageOps.contain(image.convert("RGBA"), (385, 348), Image.Resampling.LANCZOS)
        backdrop = Image.new("RGB", shown.size, roles.surface)
        backdrop.paste(shown, mask=shown.getchannel("A"))
        palette = [channel for sample in context.swatches for channel in sample.rgb]
        lookup = Image.new("P", (1, 1))
        lookup.putpalette(palette + palette[-3:]*251)
        expected = Frame(context.theme, roles, (500, 500)).image
        mapped = backdrop.quantize(palette=lookup, dither=Image.Dither.NONE).convert("RGB")
        expected.paste(mapped, ((467-mapped.width)//2, (440-mapped.height)//2))
        assert frame.image.tobytes() == expected.tobytes()
