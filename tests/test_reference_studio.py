"""The interactive Studio state is exercised with its HTTP client and real API routes."""

from urllib.parse import urlsplit

from fastapi.testclient import TestClient
import pytest
import requests
from streamlit.testing.v1 import AppTest

from app.art_directions import ART_DIRECTIONS
from app.generation_context import context_from_reference
from app.guidance import CreativeContent, CreativeSettings
from app.main import app
from app.reference_analysis import analyze_reference
from app.reference_generation import generate_resource
from scripts.generate_guided_evidence import synthetic_reference
from studio.client import PaletteForgeClient


@pytest.fixture
def transport(monkeypatch):
    original_init = PaletteForgeClient.__init__
    calls = []
    failures = []

    with TestClient(app) as api:
        class LocalTransport:
            def request(self, *, method, url, params, json, timeout, files=None, allow_redirects=True):
                target = urlsplit(url)
                endpoint = target.path + (f"?{target.query}" if target.query else "")
                if endpoint.startswith("/v1/reference/"):
                    assert target.hostname == "127.0.0.1"
                    assert not allow_redirects
                    assert files["image"][0] == "reference.bin"
                    calls.append(endpoint)
                    if failures:
                        raise failures.pop(0)
                elif target.hostname != "127.0.0.1":
                    raise requests.ConnectionError()
                return api.request(method, endpoint, params=params, json=json, files=files,
                                   follow_redirects=allow_redirects)

        def __init__(self, base_url="http://127.0.0.1:8000", session=None, timeout=15.0):
            original_init(self, base_url, LocalTransport(), timeout)

        monkeypatch.setattr(PaletteForgeClient, "__init__", __init__)
        yield calls, failures


def _navigate(studio, name):
    studio.radio(key="nav_radio").set_value(name).run()
    assert not studio.exception


def _upload(studio, pattern):
    studio.get("file_uploader")[0].set_value((f"{pattern}.png", synthetic_reference(pattern), "image/png")).run()
    assert not studio.exception


def _private_downloads(studio):
    return "\n".join(element.proto.srcdoc for element in studio.get("iframe"))


def _studio():
    studio = AppTest.from_file("../studio/app.py", default_timeout=15).run()
    assert not studio.exception
    return studio


def test_active_source_integrates_shared_controls_and_modules(transport):
    calls, _ = transport
    studio = _studio()
    assert studio.radio(key="nav_radio").options == [
        "Art Gallery", "Reference Studio", "Palette Inspector", "Game Themes",
        "Game Asset Kit", "Prediction Lab", "Print Studio", "About & Credits",
    ]
    assert tuple(studio.selectbox(key="sidebar_variant_select").options) == tuple(ART_DIRECTIONS)
    _navigate(studio, "Reference Studio")
    assert studio.button(key="reference_analyze").disabled
    _upload(studio, "grid")
    assert not calls
    studio.button(key="reference_analyze").click().run()
    assert calls == ["/v1/reference/analyze"]
    assert "reference-palette.json" in _private_downloads(studio)
    assert "reference-palette.css" in _private_downloads(studio)
    assert "reference-analysis.json" in _private_downloads(studio)
    assert "/media/" not in _private_downloads(studio)
    assert tuple(studio.selectbox(key="ref_theme_main").options) == ("AUTO", *ART_DIRECTIONS)
    assert studio.slider(key="ref_influence_main").proto.disabled
    studio.selectbox(key="ref_level_main").set_value("composition").run()
    studio.slider(key="ref_influence_main").set_value(80).run()
    studio.selectbox(key="ref_mode_main").set_value("flexible").run()
    assert studio.selectbox(key="sidebar_mode_select").value == "flexible"
    studio.button(key="reference_activate").click().run()
    studio.selectbox(key="sidebar_reference_variant").set_value("SYNAPSE").run()
    assert studio.selectbox(key="ref_theme_main").value == "SYNAPSE"
    studio.button(key="ref_studio_generate").click().run()
    assert "paletteforge-reference-title.png" in _private_downloads(studio)
    assert studio.session_state["reference_result"][1].metadata["x-generation-influence"] == "80.0"
    studio.selectbox(key="sidebar_mode_select").set_value("strict").run()
    assert studio.selectbox(key="ref_mode_main").value == "strict"
    assert "paletteforge-reference-title.png" not in _private_downloads(studio)
    _navigate(studio, "Palette Inspector")
    assert "reference-palette.json" in _private_downloads(studio)
    for module, prefix, choice, expected in (
        ("Game Themes", "ref_themes", "hud", "hud.png"),
        ("Game Asset Kit", "ref_kit", "kit", "kit.zip"),
        ("Print Studio", "ref_print", "print", "print.png"),
    ):
        _navigate(studio, module)
        studio.selectbox(key=f"{prefix}_kind").set_value(choice).run()
        studio.button(key=f"{prefix}_generate").click().run()
        assert not studio.exception
        assert f"paletteforge-reference-{expected}" in _private_downloads(studio)
    assert studio.session_state["reference_result"][1].metadata["x-original-included"] == "false"
    consent = next(box for box in studio.checkbox if box.key.startswith("ref_consent_"))
    consent.check().run()
    studio.button(key="ref_print_generate").click().run()
    assert studio.session_state["reference_result"][1].metadata["x-original-included"] == "true"
    _navigate(studio, "Prediction Lab")
    studio.button(key="ref_predict").click().run()
    assert {metric.label for metric in studio.metric} == {"Año experimental", "Departamento experimental"}
    assert calls.count("/v1/reference/analyze") == 1
    _navigate(studio, "Art Gallery")
    studio.button(key="preset_141168").click().run()
    assert studio.session_state["active_source"] == "catalogue"
    assert studio.session_state["selected_artwork_id"] == 141168
    assert studio.session_state["reference_level"] == "composition"
    assert studio.session_state["reference_theme"] == "SYNAPSE"


def test_replacement_removal_retry_and_session_isolation(transport):
    calls, failures = transport
    studio = _studio()
    _navigate(studio, "Reference Studio")
    _upload(studio, "grid")
    failures.append(requests.Timeout())
    studio.button(key="reference_analyze").click().run()
    assert "tiempo de espera" in studio.warning[0].value
    studio.button(key="reference_analyze").click().run()
    studio.button(key="reference_activate").click().run()
    studio.button(key="ref_studio_generate").click().run()
    first = studio.session_state["reference_selection"].sha256
    fresh = _studio()
    _navigate(fresh, "Reference Studio")
    assert fresh.session_state["reference_selection"] is None and not _private_downloads(fresh)
    _upload(fresh, "curves")
    assert fresh.session_state["reference_selection"].sha256 != first
    assert studio.session_state["reference_selection"].sha256 == first
    _upload(studio, "curves")
    assert studio.session_state["active_source"] == "catalogue"
    assert studio.session_state["reference_selection"].analysis is None
    assert not _private_downloads(studio)
    studio.button(key="reference_remove").click().run()
    assert studio.session_state["reference_selection"] is None
    assert any("Referencia eliminada" in item.value for item in studio.caption)
    assert calls.count("/v1/reference/analyze") == 2


def test_invalid_file_and_untrusted_backend_never_receive_an_upload(transport):
    calls, _ = transport
    studio = _studio()
    _navigate(studio, "Reference Studio")
    studio.get("file_uploader")[0].set_value(("not-photo.png", b"%PDF-1.7", "image/png")).run()
    assert studio.error and not calls
    _upload(studio, "grid")
    api_input = next(item for item in studio.text_input if item.label == "URL base FastAPI")
    api_input.set_value("https://untrusted.example.invalid").run()
    assert studio.button(key="reference_analyze").disabled and not calls


def test_adaptive_title_matches_engine_and_invalidates_options(transport):
    studio = _studio()
    _navigate(studio, "Reference Studio")
    _upload(studio, "grid")
    studio.button(key="reference_analyze").click().run()
    studio.selectbox(key="ref_theme_main").set_value("ORBIT").run()
    studio.selectbox(key="ref_level_main").set_value("composition").run()
    studio.slider(key="ref_influence_main").set_value(75).run()
    studio.checkbox(key="ref_variation_main").check().run()
    studio.number_input(key="ref_seed_main").set_value(247).run()
    studio.text_input(key="ref_text_game_name").set_value("Orbital Junction").run()
    studio.button(key="ref_studio_generate").click().run()
    assert not studio.exception
    actual = studio.session_state["reference_result"][1]
    context = context_from_reference(analyze_reference(synthetic_reference("grid")), CreativeSettings(
        theme="ORBIT", level="composition", influence=75, seed=247, variation=True,
        content=CreativeContent(game_name="Orbital Junction"),
    ))
    expected = generate_resource(context, "title")
    assert actual.data == expected.png
    assert actual.metadata["x-composition-strategy"] == expected.manifest["composition"]["strategy"]
    assert actual.metadata["x-reference-sha256"] == context.reference_hash
    for widgets, key, value in (("selectbox", "ref_theme_main", "SYNAPSE"),
                                ("slider", "ref_influence_main", 50),
                                ("selectbox", "ref_level_main", "style")):
        before = len(transport[0])
        getattr(studio, widgets)(key=key).set_value(value).run()
        assert len(transport[0]) == before
        assert "reference_result" not in studio.session_state
        studio.button(key="ref_studio_generate").click().run()
        assert "reference_result" in studio.session_state
