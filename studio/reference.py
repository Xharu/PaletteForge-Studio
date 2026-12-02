"""Reference Studio and the private-source panels of the existing modules."""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
from dataclasses import dataclass, replace
from html import escape
from io import BytesIO
from math import ceil
from threading import BoundedSemaphore
from time import monotonic
from typing import Any

import streamlit as st
from PIL import Image, ImageOps

from app.art_directions import ART_DIRECTIONS
from app.guidance import CONTENT_LIMITS
from app.reference_images import (
    MAX_REFERENCE_BYTES, ReferenceAnalysisError, _validate_image_header, check_raster_input,
)
from studio.client import CLOUD_MODE, ApiClientError, PaletteForgeClient, ReferenceDownload
from studio.palette_view import show_palette_swatches
from studio.presentation import GENERATION_MODES, MODE_LABELS
from studio.styles import render_page_header, render_swatch_strip

THEMES = ("AUTO", *ART_DIRECTIONS)
LEVEL_NAMES = {"palette": "Palette Only", "style": "Palette + Style", "composition": "Palette + Style + Composition"}
ORIENTATION_NAMES = {"horizontal": "horizontal", "vertical": "vertical", "ascending": "diagonal ascendente",
                     "descending": "diagonal descendente", "mixed": "mixta"}
STRATEGY_NAMES = {
    "central-sanctuary": "Santuario central", "lateral-architecture": "Arquitectura lateral",
    "monumental-nave": "Nave monumental", "horizontal-panorama": "Panorama horizontal",
    "diagonal-route": "Ruta diagonal", "modular-map": "Cartografía modular", "central-core": "Núcleo central",
    "lateral-telemetry": "Telemetría lateral", "asymmetric-orbit": "Órbita asimétrica",
    "urban-grid": "Retícula urbana", "stepped-district": "Distrito escalonado",
    "diagonal-data-flow": "Flujo diagonal", "central-lunar-sanctuary": "Santuario lunar",
    "organic-asymmetry": "Asimetría orgánica", "contemplative-expanse": "Horizonte contemplativo",
    "historical-structure": "Estructura base", "base-with-offsets": "Estructura base con desplazamientos",
    "card-emblem": "Emblema de carta", "loading-focus": "Foco de carga", "atlas-spacing": "Espaciado del atlas",
    "editorial-plate": "Placa editorial", "kit-resource-layouts": "Distribución por recurso",
}
STRATEGY_REASONS = {
    "balanced_center": "La actividad favorece un eje central.",
    "lateral_mass": "La actividad descentrada permite dar más espacio a un lado.",
    "vertical_axis": "Predominan los bordes verticales.",
    "diagonal_axis": "La diagonal de mayor peso ordena la trayectoria del motivo.",
    "modular_regions": "La retícula o el eje vertical favorecen una cartografía modular.",
    "panoramic_axis": "La estructura admite una franja panorámica.",
    "ordered_telemetry": "La actividad lateral o modular favorece separar motivo y telemetría.",
    "urban_modules": "La estructura favorece una agrupación en módulos.",
    "open_regions": "Las regiones de baja actividad dejan más espacio alrededor del motivo.",
    "bounded_coordinates": "El formato limita los desplazamientos dentro de sus regiones.",
    "base_structure": "Se conserva la distribución principal del tema.",
}
RESOURCE_LABELS = {
    "title": "Title Screen", "hud": "Game HUD", "card": "Inventory Card", "loading": "Loading Screen",
    "components": "Component Atlas", "poster": "Póster estándar", "print": "Editorial A4", "kit": "Game Asset Kit ZIP",
}
CONTENT_LABELS = {
    "game_name": "Nombre del videojuego", "subtitle": "Subtítulo", "universe_name": "Nombre del universo",
    "item_name": "Nombre del objeto", "description": "Descripción", "poster_title": "Título del póster",
    "project_name": "Nombre del proyecto",
}
_DEFAULTS = {
    "reference_theme": "AUTO", "reference_level": "palette", "reference_influence": 0,
    "reference_seed": 42, "reference_variation": False,
    **{f"reference_{field}": "" for field in CONTENT_LABELS},
}
_PREVIEW_SLOT = BoundedSemaphore(1)
_SESSION_ACTIONS = 6
_SESSION_WINDOW = 60


@dataclass(frozen=True)
class ReferenceSelection:
    data: bytes
    name: str
    sha256: str
    preview: bytes
    dimensions: tuple[int, int]
    analysis: dict[str, Any] | None = None


def init_reference_state() -> None:
    for key, value in {**_DEFAULTS, "active_source": "catalogue", "reference_upload_epoch": 0,
                       "reference_selection": None}.items():
        st.session_state.setdefault(key, value)


def active_reference() -> ReferenceSelection | None:
    current = st.session_state.get("reference_selection")
    if current is not None and current.analysis is not None and st.session_state.get("active_source") == "reference":
        return current
    return None


def _clear_results() -> None:
    st.session_state.pop("reference_result", None)


def _clear_reference_results() -> None:
    _clear_results()
    st.session_state.pop("reference_prediction", None)
    for key in list(st.session_state):
        if key.startswith("ref_consent_"):
            del st.session_state[key]


def use_catalogue() -> None:
    if st.session_state.get("active_source") == "reference":
        _clear_reference_results()
    st.session_state["active_source"] = "catalogue"


def api_changed() -> None:
    use_catalogue()
    _clear_reference_results()
    selection = st.session_state.get("reference_selection")
    if selection:
        st.session_state["reference_selection"] = replace(selection, analysis=None)


def _activate_reference() -> None:
    current = st.session_state["reference_selection"]
    if current and current.analysis:
        _clear_reference_results()
        st.session_state["active_source"] = "reference"


def _remove_reference() -> None:
    use_catalogue()
    _clear_reference_results()
    st.session_state["reference_selection"] = None
    st.session_state.pop("reference_upload_error", None)
    st.session_state["reference_removed"] = True
    st.session_state["reference_upload_epoch"] += 1


def _preview(data: bytes) -> tuple[bytes, tuple[int, int]]:
    fmt = check_raster_input(data)
    with Image.open(BytesIO(data), formats=[fmt]) as source:
        _validate_image_header(source)
        w, h = source.size
        orientation = source.getexif().get(274, 1)
        dimensions = (h, w) if orientation in (5, 6, 7, 8) else (w, h)
        source.thumbnail((560, 560), Image.Resampling.BILINEAR)
        normalized = ImageOps.exif_transpose(source).convert("RGBA")
        normalized.info.clear()
        with BytesIO() as image:
            normalized.save(image, format="PNG")
            return image.getvalue(), dimensions


def _receive_upload(key: str) -> None:
    uploaded = st.session_state.get(key)
    use_catalogue()
    _clear_reference_results()
    st.session_state["reference_selection"] = None
    st.session_state.pop("reference_upload_error", None)
    st.session_state["reference_removed"] = uploaded is None
    if uploaded is None:
        return
    if uploaded.size > MAX_REFERENCE_BYTES:
        st.session_state["reference_upload_error"] = "La referencia supera 10 MB."
        return
    if not _PREVIEW_SLOT.acquire(blocking=False):
        st.session_state["reference_upload_error"] = "La vista previa está ocupada. Vuelve a seleccionar el archivo."
        return
    try:
        data = uploaded.getvalue()
        preview, dimensions = _preview(data)
    except ReferenceAnalysisError as exc:
        st.session_state["reference_upload_error"] = str(exc)
        return
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        st.session_state["reference_upload_error"] = "La imagen está dañada o tiene dimensiones no válidas."
        return
    finally:
        _PREVIEW_SLOT.release()
    name = uploaded.name.replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(c for c in name if c.isprintable())[:100]
    st.session_state["reference_selection"] = ReferenceSelection(
        data, name or "Referencia", hashlib.sha256(data).hexdigest(), preview, dimensions
    )


def _sync_value(model_key: str, widget_key: str) -> None:
    st.session_state[model_key] = st.session_state[widget_key]
    _clear_results()


def synced_widget(method, label: str, model_key: str, widget_key: str, **kwargs):
    """One canonical value and a disposable key for each widget instance."""
    if st.session_state.get(widget_key) != st.session_state[model_key]:
        st.session_state[widget_key] = st.session_state[model_key]
    return method(label, key=widget_key, on_change=_sync_value, args=(model_key, widget_key), **kwargs)


def enable_flexible() -> None:
    st.session_state["generation_mode"] = "flexible"
    _clear_results()


def _reset_settings() -> None:
    for key, value in _DEFAULTS.items():
        st.session_state[key] = value
    st.session_state["generation_mode"] = "strict"
    _clear_results()


def _renew_seed() -> None:
    st.session_state["reference_seed"] = secrets.randbits(32)
    st.session_state["reference_variation"] = True
    _clear_results()


def _uri(data: bytes, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


def _show_private_image(data: bytes, caption: str) -> None:
    st.image(_uri(data, "image/png"), caption=caption, width="stretch")


def _private_download(data: bytes, name: str, mime: str, label: str) -> None:
    # Inline in this session's websocket tree. Streamlit's default download media
    # URL is process-wide, so private files never enter its MediaFileManager.
    st.iframe(
        '<meta charset="utf-8"><style>body{margin:0;font:14px system-ui}'
        'a{color:#101214;background:#E5B77C;border-radius:6px;padding:8px 12px;display:inline-block}'
        'a:focus-visible{outline:2px solid #E5B77C;outline-offset:2px}</style>'
        f'<a download="{escape(name, quote=True)}" href="{_uri(data, mime)}">{escape(label)}</a>',
        height=44, tab_index=0, alt=label,
    )


def _as_json(data: Any) -> bytes:
    return json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")


def show_private_palette(selection: ReferenceSelection) -> None:
    analysis = selection.analysis
    assert analysis is not None
    show_palette_swatches(analysis["palette"])
    roles = analysis["roles"]
    st.caption("  ·  ".join(f"{role} {roles[role]}" for role in ("dark", "light", "accent")))
    st.caption(f"Color dominante {analysis['chromatic']['dominant']}")
    contrast = analysis["contrast"]
    status = "compatible" if analysis["strict_compatible"] else "incompatible"
    st.write(f"**Strict {status}** · máximo {contrast['max_ratio']:.2f}:1")
    st.caption("Flexible puede incorporar blanco o negro solo para texto.")
    with st.expander("Pares de contraste para texto normal"):
        pair_rows = [{"Fondo": p["bg_hex"], "Texto": p["fg_hex"], "Razón": round(p["ratio"], 4),
                      "Nivel": "AAA y AA" if p["ratio"] >= 7 else "AA"} for p in contrast["aa_pairs"]]
        if pair_rows:
            st.dataframe(pair_rows, hide_index=True)
        else:
            st.caption("Ningún par de la paleta alcanza 4,5:1.")
    c1, c2, c3 = st.columns(3)
    with c1:
        _private_download(_as_json({"palette": analysis["palette"], "roles": roles}),
                          "reference-palette.json", "application/json", "Descargar paleta JSON")
    with c2:
        css = ":root {\n" + "".join(
            f"  --pf-color-{i}: {item['hex']};\n  --pf-share-{i}: {item['share']};\n"
            for i, item in enumerate(analysis["palette"], 1)
        ) + "".join(f"  --pf-{role}: {roles[role]};\n" for role in ("dark", "light", "accent")) + "}\n"
        _private_download(css.encode("utf-8"), "reference-palette.css", "text/css", "Descargar variables CSS")
    with c3:
        _private_download(_as_json(analysis), "reference-analysis.json", "application/json", "Descargar análisis")


def _show_analysis_details(analysis: dict[str, Any]) -> None:
    visual = analysis["visual"]
    structure = visual.get("structure", {})
    if structure.get("available"):
        heading = ORIENTATION_NAMES.get(structure["orientation"], "sin orientación concluyente")
        st.caption(f"Perfil estructural · {heading} · modularidad {structure['modularity']:.2f}")
    with st.expander("Descriptores visuales"):
        if not visual.get("available"):
            st.info("La muestra procesada no tiene descriptores espaciales disponibles.")
        else:
            for name, key in (("Luminosidad", "mean_luma"), ("Saturación", "mean_saturation"),
                              ("Bordes", "edge_density"), ("Simetría bilateral", "left_right_symmetry"),
                              ("Complejidad", "complexity")):
                value = visual.get(key)
                st.caption(f"{name} · {value:.2%}" if value is not None else f"{name} · sin datos")
            focus = visual.get("focal_point")
            if focus:
                st.caption(f"Foco aproximado · x {focus['x']:.2%}, y {focus['y']:.2%}")
            if mass := structure.get("mass_center"):
                st.caption(f"Centro de actividad · x {mass['x']:.2%}, y {mass['y']:.2%} · zonas despejadas {structure['openness']:.0%}")
            st.dataframe([{"Fila": item["row"]+1, "Columna": item["column"]+1,
                          "Luma": item["mean_luma"], "Poco detalle": item["low_detail"]}
                         for item in visual["spatial_cells"]], hide_index=True)
    recommendation = analysis["recommendation"]
    st.subheader(f"Tema recomendado · {recommendation['recommended']}")
    st.caption("Afinidades heurísticas de la estructura de píxeles. Puedes elegir otro tema en Dirección artística.")
    st.dataframe([{
        "Tema": row["theme"], "Género": ART_DIRECTIONS[row["theme"]].genre,
        "Afinidad": f"{row['score']:.3f}",
        "Factores principales": ", ".join(
            factor[0] for factor in sorted(row["factors"], key=lambda f: f[1]*f[2], reverse=True)[:3]
        ) or "Sin descriptores",
    } for row in recommendation["ranking"]], hide_index=True)


def _show_error(exc: ApiClientError) -> None:
    if exc.code == "TIMEOUT_ERROR":
        st.warning("Terminó el tiempo de espera. El backend puede estar iniciándose. Vuelve a pulsar la acción para reintentar.")
    elif exc.retry_after is not None:
        st.warning(f"{exc.message} Puedes reintentar en {exc.retry_after} s.")
    elif exc.status_code == 503:
        st.warning("El backend puede estar iniciándose o temporalmente indisponible. Reintenta manualmente.")
    else:
        st.error(f"{exc.message} ({exc.code})")


def _allow_action() -> bool:
    if not CLOUD_MODE:
        return True
    now = monotonic()
    recent = [stamp for stamp in st.session_state.get("reference_action_times", [])
              if now - stamp < _SESSION_WINDOW]
    if len(recent) >= _SESSION_ACTIONS:
        st.warning(f"Límite de acciones de esta sesión. Puedes reintentar en {ceil(_SESSION_WINDOW-now+recent[0])} s.")
        return False
    st.session_state["reference_action_times"] = [*recent, now]
    return True


def _settings() -> None:
    st.subheader("Configuración creativa")
    c1, c2, c3 = st.columns(3)
    with c1:
        synced_widget(st.selectbox, "Dirección artística", "reference_theme", "ref_theme_main", options=THEMES)
    with c2:
        synced_widget(st.selectbox, "Nivel de referencia", "reference_level", "ref_level_main",
                      options=tuple(LEVEL_NAMES), format_func=LEVEL_NAMES.__getitem__)
    with c3:
        synced_widget(st.selectbox, "Modo cromático", "generation_mode", "ref_mode_main",
                      options=GENERATION_MODES, format_func=MODE_LABELS.__getitem__)
    synced_widget(st.slider, "Influencia", "reference_influence", "ref_influence_main", min_value=0, max_value=100,
                  disabled=st.session_state["reference_level"] == "palette",
                  help="Controla la adaptación procedural. La escala no mide similitud con la imagen.")
    with st.expander("Contenido, semilla y variaciones"):
        for field, label in CONTENT_LABELS.items():
            synced_widget(st.text_input, label, f"reference_{field}", f"ref_text_{field}",
                          max_chars=CONTENT_LIMITS[field])
        synced_widget(st.checkbox, "Variación reproducible", "reference_variation", "ref_variation_main")
        synced_widget(st.number_input, "Semilla", "reference_seed", "ref_seed_main",
                      min_value=0, max_value=2**32-1, step=1, disabled=not st.session_state["reference_variation"])
        st.button("Generar nueva semilla", on_click=_renew_seed)
        st.button("Restaurar parámetros predeterminados", on_click=_reset_settings)


def _options(selection: ReferenceSelection, include_original: bool) -> dict[str, Any]:
    state = st.session_state
    level = state["reference_level"]
    return {
        "expected_sha256": selection.sha256, "theme": state["reference_theme"], "mode": state["generation_mode"],
        "level": level, "influence": 0 if level == "palette" else state["reference_influence"],
        "seed": state["reference_seed"], "variation": state["reference_variation"], "include_original": include_original,
        "content": {key: state[f"reference_{key}"] for key in CONTENT_LABELS if state[f"reference_{key}"]},
    }


def show_reference_resources(client: PaletteForgeClient, selection: ReferenceSelection,
                             kinds: tuple[str, ...], prefix: str) -> None:
    analysis = selection.analysis
    assert analysis is not None
    if not client.supports_private_reference():
        st.warning("Selecciona la URL API configurada por el operador para enviar referencias privadas.")
        return
    kind = st.selectbox("Recurso", kinds, format_func=RESOURCE_LABELS.__getitem__, key=f"{prefix}_kind")
    include_original = False
    if kind in ("poster", "print"):
        include_original = st.checkbox(
            "Autorizo incluir mi imagen en este póster",
            key=f"ref_consent_{prefix}_{kind}_{selection.sha256}",
            help="El backend verificará el hash y cuantizará la imagen a los cinco colores de la paleta.",
        )
    options = _options(selection, include_original)
    signature = (client.base_url, kind, json.dumps(options, sort_keys=True))
    blocked = options["mode"] == "strict" and not analysis["strict_compatible"]
    if blocked:
        st.warning("El contraste de esta paleta es insuficiente para Strict.")
        st.button("Activar Flexible — Creative Mode", key=f"{prefix}_flex", on_click=enable_flexible)
    label = "Preparar kit ZIP completo" if kind == "kit" else f"Generar {RESOURCE_LABELS[kind]}"
    if st.button(label, key=f"{prefix}_generate", type="primary", disabled=blocked) and _allow_action():
        _clear_results()
        try:
            with st.spinner("Generando en FastAPI…"):
                result = client.get_reference_download(selection.data, kind, options)
            st.session_state["reference_result"] = (signature, result)
        except ApiClientError as exc:
            _show_error(exc)
    cached = st.session_state.get("reference_result")
    if blocked or not cached or cached[0] != signature:
        return
    result: ReferenceDownload = cached[1]
    meta = result.metadata
    st.success(f"{RESOURCE_LABELS[kind]} · {meta.get('x-art-direction')} · listo")
    st.caption(
        f"Modo {meta.get('x-generation-mode')} · nivel {meta.get('x-generation-level')} · "
        f"influencia {meta.get('x-generation-influence')} · semilla {meta.get('x-generation-seed')}"
    )
    st.caption(f"Contraste mínimo {meta.get('x-contrast-min')}:1 · auxiliares {meta.get('x-auxiliary-colors') or 'ninguno'}")
    if strategy := STRATEGY_NAMES.get(meta.get("x-composition-strategy")):
        explanation = STRATEGY_REASONS.get(meta.get("x-composition-reason"), "")
        st.caption(f"{strategy} · {explanation}")
        st.caption(f"Escala del motivo {meta['x-motif-scale']} · densidad ornamental {meta['x-ornament-density']}")
    warnings = meta.get("x-reference-warnings", "")
    if warnings:
        st.caption(f"Avisos del análisis · {warnings.replace(',', ' · ')}")
    if kind != "kit":
        st.caption(f"{meta.get('x-image-width')} × {meta.get('x-image-height')} px")
        _show_private_image(result.data, RESOURCE_LABELS[kind])
    suffix = "zip" if kind == "kit" else "png"
    _private_download(result.data, f"paletteforge-reference-{kind}.{suffix}", result.mime,
                      f"Descargar {suffix.upper()}")


def render_reference_studio(client: PaletteForgeClient) -> None:
    st.markdown(render_page_header(
        "REFERENCIA PERSONAL", "Reference Studio",
        "Transforma tu propia inspiración visual en una paleta cromática, una dirección artística y un universo creativo.",
    ), unsafe_allow_html=True)
    st.caption("PNG, JPG, JPEG o WebP estático · hasta 10 MB por imagen.")
    st.info(
        "Usa una imagen que tengas autorización para utilizar. Al analizar, generar o predecir, Studio envía "
        "la imagen al backend configurado, Render en producción. El archivo y los resultados se mantienen "
        "en memoria de esta sesión. Puedes retirar la referencia. La imagen no se publica en Art Gallery "
        "ni se agrega al dataset o al entrenamiento."
    )
    upload_key = f"reference_upload_{st.session_state['reference_upload_epoch']}"
    st.file_uploader("Subir referencia", type=["png", "jpg", "jpeg", "webp"], max_upload_size=10,
                     key=upload_key, on_change=_receive_upload, args=(upload_key,))
    if error := st.session_state.get("reference_upload_error"):
        st.error(error)
    selection = st.session_state["reference_selection"]
    if not selection:
        if st.session_state.get("reference_removed"):
            st.caption("Referencia eliminada. La fuente activa es Catálogo CC0.")
        st.button("Analyze Reference", key="reference_analyze", type="primary", disabled=True)
        return
    _show_private_image(selection.preview, "Vista previa de la referencia")
    st.text(f"{selection.name} · {selection.dimensions[0]} × {selection.dimensions[1]} px · {len(selection.data):,} bytes")
    st.button("Eliminar referencia", on_click=_remove_reference, key="reference_remove")
    allowed = client.supports_private_reference()
    if not allowed:
        st.warning("Solo se puede enviar la referencia al backend configurado por el operador.")
    if st.button("Analyze Reference", key="reference_analyze", type="primary",
                 disabled=selection.analysis is not None or not allowed) and _allow_action():
        try:
            with st.spinner("Analizando la referencia en FastAPI…"):
                selection = replace(selection, analysis=client.analyze_reference(selection.data))
            st.session_state["reference_selection"] = selection
            st.rerun()
        except ApiClientError as exc:
            _show_error(exc)
    if selection.analysis is None:
        st.caption("Referencia seleccionada. Confirma el análisis para continuar.")
        return
    st.success(f"Análisis completado · {selection.analysis['processing_ms']:.0f} ms en el backend")
    st.button("Use as active reference", on_click=_activate_reference, key="reference_activate",
              disabled=st.session_state["active_source"] == "reference" or not allowed)
    show_private_palette(selection)
    _show_analysis_details(selection.analysis)
    _settings()
    show_reference_resources(client, selection, tuple(RESOURCE_LABELS), "ref_studio")


def show_private_prediction(client: PaletteForgeClient, selection: ReferenceSelection) -> None:
    st.warning("Referencia externa al dominio del entrenamiento. La predicción de año y departamento es experimental "
               "y carece de valor de atribución histórica.")
    st.markdown(render_swatch_strip(selection.analysis["palette"]), unsafe_allow_html=True)
    signature = (client.base_url, selection.sha256)
    if st.button("Ejecutar predicción", key="ref_predict", type="primary") and _allow_action():
        st.session_state.pop("reference_prediction", None)
        try:
            with st.spinner("Consultando modelos en FastAPI…"):
                result = client.predict_reference(selection.data, selection.sha256)
            st.session_state["reference_prediction"] = (signature, result)
        except ApiClientError as exc:
            _show_error(exc)
    previous = st.session_state.get("reference_prediction")
    if previous and previous[0] == signature:
        result = previous[1]
        a, b = st.columns(2)
        a.metric("Año experimental", f"{result['predicted_year']:.1f}")
        b.metric("Departamento experimental", result["predicted_department"])
        st.caption(f"Modelos · {result['model_version']}")
        st.dataframe([{"Departamento": name, "Probabilidad del modelo": value}
                      for name, value in sorted(result["department_probabilities"].items(),
                                                key=lambda item: -item[1])], hide_index=True)
