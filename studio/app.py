"""Palette Forge Studio — Streamlit frontend consuming FastAPI over HTTP."""

from __future__ import annotations

from typing import Any

import streamlit as st

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) in sys.path:
    sys.path.remove(str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT))

from studio.client import CLOUD_MODE, DEFAULT_API_URL, ApiClientError, PaletteForgeClient
from studio.palette_view import show_palette_swatches
from studio.reference import (
    THEMES, active_reference, api_changed, enable_flexible, init_reference_state,
    render_reference_studio, show_private_palette, show_private_prediction,
    show_reference_resources, synced_widget, use_catalogue,
)
from studio.presentation import (
    ACCESSIBILITY_FILTER_OPTIONS,
    ASSET_SPECS,
    GENERATION_MODES,
    MODE_LABELS,
    SHOWCASE_ARTWORKS,
    STYLE_VARIANTS,
    VARIANT_DESCRIPTIONS,
    build_asset_filename,
    build_contrast_matrix,
    filter_artworks_catalog,
    format_artwork_label,
    get_thumbnail_path,
    validate_custom_palette_input,
)
from studio.styles import (
    TOKENS,
    get_studio_css,
    render_contrast_matrix_html,
    render_gallery_thumbnail_html,
    render_page_header,
    render_swatch_strip,
)

MODULES: tuple[str, ...] = (
    "Art Gallery",
    "Reference Studio",
    "Palette Inspector",
    "Game Themes",
    "Game Asset Kit",
    "Prediction Lab",
    "Print Studio",
    "About & Credits",
)


def _enable_flexible_mode() -> None:
    enable_flexible()


def _init_session_state() -> None:
    defaults: dict[str, Any] = {
        "api_url": DEFAULT_API_URL,
        "selected_artwork_id": 112626,
        "selected_artwork_title": SHOWCASE_ARTWORKS[0]["title"],
        "selected_variant": "NOCTURNE",
        "generation_mode": "strict",
        "active_module": "Art Gallery",
        "gallery_page": 1,
        "gallery_limit": 12,
        "gallery_department": "Todos",
        "gallery_accessibility": "all",
        "gallery_search": "",
        "render_cache": {},
        "prediction_result": None,
        "prediction_signature": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
    init_reference_state()


def _pick_catalogue_variant(label: str, key: str) -> str:
    return synced_widget(st.selectbox, label, "selected_variant", key, options=STYLE_VARIANTS)


def _get_client() -> PaletteForgeClient:
    return PaletteForgeClient(base_url=st.session_state["api_url"])


@st.cache_data(ttl=300, max_entries=8, show_spinner=False)
def _fetch_connection_status(api_url: str) -> dict[str, Any]:
    return PaletteForgeClient(base_url=api_url, timeout=4.0).check_connection()


@st.cache_data(ttl=300, max_entries=64, show_spinner=False)
def _fetch_artworks_page(
    api_url: str,
    page: int,
    limit: int,
    department: str | None,
    accessibility: str | None = None,
) -> dict[str, Any]:
    return PaletteForgeClient(base_url=api_url).list_artworks(
        page=page,
        limit=limit,
        department=department,
        accessibility=accessibility,
    )


@st.cache_data(ttl=300, max_entries=4, show_spinner=False)
def _fetch_catalog_index(api_url: str) -> list[dict[str, Any]]:
    """Load full catalog via paginated API calls (cached) for department list and search."""
    client = PaletteForgeClient(base_url=api_url)
    first = client.list_artworks(page=1, limit=50)
    items = list(first.get("items", []))
    total = int(first.get("total", len(items)))
    page = 2
    while len(items) < total:
        batch = client.list_artworks(page=page, limit=50)
        batch_items = batch.get("items", [])
        if not batch_items:
            break
        items.extend(batch_items)
        page += 1
    return items


@st.cache_data(ttl=300, max_entries=96, show_spinner=False)
def _fetch_palette(api_url: str, artwork_id: int) -> dict[str, Any]:
    return PaletteForgeClient(base_url=api_url).get_artwork_palette(artwork_id)


@st.cache_data(ttl=300, max_entries=96, show_spinner=False)
def _fetch_contrast(api_url: str, artwork_id: int) -> dict[str, Any]:
    return PaletteForgeClient(base_url=api_url).get_artwork_contrast(artwork_id)


def _render_api_error(exc: ApiClientError, retry_key: str) -> None:
    status_tag = f"HTTP {exc.status_code}" if exc.status_code else exc.code
    st.error(f"[{status_tag} · {exc.code}] {exc.message}")
    if exc.retry_after is not None:
        st.caption(f"Puedes reintentar en {exc.retry_after} s.")
    if exc.details:
        for detail in exc.details:
            field = detail.get("field", "general")
            msg = detail.get("message", "")
            st.caption(f"Detalle ({field}): {msg}")
    if exc.code == "CONNECTION_ERROR":
        st.code(
            ".\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000",
            language="powershell",
        )
    elif exc.code == "CACHE_UNAVAILABLE":
        st.info(
            "La imagen original en caché local no está disponible para esta obra. "
            "Ejecuta `python -m scripts.hydrate_cache` para restaurar la caché."
        )
    if st.button("Reintentar consulta", key=f"retry_{retry_key}"):
        st.rerun()


def _load_active_artwork_bundle() -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    artwork_id = int(st.session_state["selected_artwork_id"])
    api_url = str(st.session_state["api_url"])
    try:
        palette_data = _fetch_palette(api_url, artwork_id)
        contrast_data = _fetch_contrast(api_url, artwork_id)
        return palette_data, contrast_data
    except ApiClientError as exc:
        _render_api_error(exc, f"bundle_{artwork_id}")
        return None, None


def _render_sidebar() -> str:
    with st.sidebar:
        st.markdown(
            f'<div class="pf-kicker">FROM MODEL TO MEDIUM</div>'
            f'<div style="font-family:Georgia,serif;font-size:22px;font-weight:600;'
            f'color:{TOKENS["text"]};margin-bottom:4px;">Palette Forge Studio</div>'
            f'<div style="font-size:12px;color:{TOKENS["muted"]};margin-bottom:16px;">'
            f'Preproducción cromática CC0</div>',
            unsafe_allow_html=True,
        )

        selected_module = st.radio(
            "Navegación",
            MODULES,
            index=MODULES.index(st.session_state["active_module"]),
            key="nav_radio",
        )
        st.session_state["active_module"] = selected_module

        st.divider()
        st.markdown("**Fuente creativa activa**")
        reference = active_reference()
        if reference:
            st.caption("Referencia personalizada · análisis disponible")
            variant = synced_widget(st.selectbox, "Variante artística", "reference_theme",
                                    "sidebar_reference_variant", options=THEMES)
            if variant == "AUTO":
                variant = reference.analysis["recommendation"]["recommended"]
                st.caption(f"AUTO recomienda {variant}")
            st.button("Volver al catálogo", on_click=use_catalogue, key="sidebar_catalogue")
        else:
            st.caption(f"ID seleccionado: CMA {st.session_state['selected_artwork_id']}")
            variant = _pick_catalogue_variant("Variante artística", "sidebar_variant_select")
            artwork = st.session_state.get("selected_artwork_title")
            if artwork:
                st.caption(artwork)
        st.caption(VARIANT_DESCRIPTIONS[variant])

        mode = synced_widget(st.selectbox, "Modo de generación", "generation_mode",
                             "sidebar_mode_select", options=GENERATION_MODES, format_func=MODE_LABELS.__getitem__)
        if mode == "strict":
            st.caption("Strict: exige 5 colores exactos de la obra (>= 4.5:1).")
        else:
            st.caption("Flexible: conserva los 5 colores y habilita texto #000000/#FFFFFF si falta contraste.")

        st.markdown("**Colección curada (aprobada)**")
        for item in SHOWCASE_ARTWORKS:
            label = f"CMA {item['id']} · {item['variant']}"
            if st.button(label, key=f"preset_{item['id']}", use_container_width=True):
                use_catalogue()
                st.session_state["selected_artwork_id"] = item["id"]
                st.session_state["selected_artwork_title"] = item["title"]
                st.session_state["selected_variant"] = item["variant"]
                st.rerun()

        st.divider()
        st.markdown("**Conexión API REST**")
        api_input = st.text_input(
            "URL base FastAPI",
            value=DEFAULT_API_URL if CLOUD_MODE else st.session_state["api_url"],
            key="api_url_input",
            disabled=CLOUD_MODE,
        )
        cleaned_url = DEFAULT_API_URL if CLOUD_MODE else api_input.strip().rstrip("/") or DEFAULT_API_URL
        if cleaned_url != st.session_state["api_url"]:
            st.session_state["api_url"] = cleaned_url
            st.session_state["render_cache"] = {}
            api_changed()
            st.rerun()

        try:
            health = _fetch_connection_status(st.session_state["api_url"])
            total = int(health.get("total", 0))
            st.markdown(
                f'<span class="pf-badge pf-badge-ok">API Conectada · {total} obras</span>',
                unsafe_allow_html=True,
            )
        except ApiClientError as exc:
            st.markdown(
                f'<span class="pf-badge pf-badge-fail">API Desconectada ({exc.code})</span>',
                unsafe_allow_html=True,
            )

        if st.button("Verificar conexión", key="btn_check_api", use_container_width=True):
            _fetch_connection_status.clear(st.session_state["api_url"])
            st.rerun()

    return selected_module


def _render_art_gallery() -> None:
    st.markdown(
        render_page_header(
            "01 · COLECCIÓN CC0",
            "Art Gallery",
            "Explora las pinturas CC0 del Cleveland Museum of Art servidas por FastAPI y selecciona una obra para inspección.",
        ),
        unsafe_allow_html=True,
    )

    api_url = str(st.session_state["api_url"])
    try:
        catalog = _fetch_catalog_index(api_url)
    except ApiClientError as exc:
        _render_api_error(exc, "gallery_index")
        return

    departments = sorted(
        {
            str(item["department"]).strip()
            for item in catalog
            if item.get("department")
        }
    )

    col_dept, col_acc, col_search, col_limit = st.columns([2, 2, 2, 1])
    with col_dept:
        dept_options = ["Todos", *departments]
        current_dept = st.session_state["gallery_department"]
        dept_idx = dept_options.index(current_dept) if current_dept in dept_options else 0
        chosen_dept = st.selectbox("Departamento", dept_options, index=dept_idx)
        if chosen_dept != st.session_state["gallery_department"]:
            st.session_state["gallery_department"] = chosen_dept
            st.session_state["gallery_page"] = 1

    with col_acc:
        acc_keys = list(ACCESSIBILITY_FILTER_OPTIONS.keys())
        current_acc = st.session_state["gallery_accessibility"]
        acc_idx = acc_keys.index(current_acc) if current_acc in acc_keys else 0
        chosen_acc = st.selectbox(
            "Compatibilidad WCAG",
            acc_keys,
            index=acc_idx,
            format_func=lambda k: ACCESSIBILITY_FILTER_OPTIONS[k],
        )
        if chosen_acc != st.session_state["gallery_accessibility"]:
            st.session_state["gallery_accessibility"] = chosen_acc
            st.session_state["gallery_page"] = 1

    with col_search:
        search_query = st.text_input(
            "Buscar (título, artista, accesión o ID)",
            value=st.session_state["gallery_search"],
            placeholder="Ej. Emmaus, Alps, 112626...",
        )
        st.session_state["gallery_search"] = search_query

    with col_limit:
        limit = st.selectbox(
            "Por página",
            (12, 20, 36),
            index=(12, 20, 36).index(st.session_state["gallery_limit"]),
        )
        if limit != st.session_state["gallery_limit"]:
            st.session_state["gallery_limit"] = limit
            st.session_state["gallery_page"] = 1

    dept_filter = None if chosen_dept == "Todos" else chosen_dept
    acc_filter = None if chosen_acc == "all" else chosen_acc
    needle = search_query.strip().lower()

    if needle:
        st.caption(
            f"Alcance de búsqueda: filtro global sobre las {len(catalog)} obras "
            "recuperadas desde GET /v1/artworks"
            + (f" en departamento '{dept_filter}'" if dept_filter else "")
            + (f" ({ACCESSIBILITY_FILTER_OPTIONS[chosen_acc]})" if acc_filter else "")
            + "."
        )
        filtered = filter_artworks_catalog(
            catalog,
            department=dept_filter,
            accessibility=acc_filter,
            search_query=search_query,
        )
        total = len(filtered)
        page_items = filtered[:limit]
        if total > limit:
            st.caption(f"Mostrando los primeros {limit} resultados de {total} coincidencias.")
    else:
        page = int(st.session_state["gallery_page"])
        try:
            page_payload = _fetch_artworks_page(
                api_url,
                page=page,
                limit=limit,
                department=dept_filter,
                accessibility=acc_filter,
            )
        except ApiClientError as exc:
            _render_api_error(exc, f"gallery_page_{page}")
            return
        page_items = page_payload.get("items", [])
        total = int(page_payload.get("total", 0))
        total_pages = max(1, (total + limit - 1) // limit)

        nav_left, nav_mid, nav_right = st.columns([1, 2, 1])
        with nav_left:
            if st.button("Anterior", disabled=(page <= 1), use_container_width=True):
                st.session_state["gallery_page"] = max(1, page - 1)
                st.rerun()
        with nav_mid:
            st.markdown(
                f'<div style="text-align:center;padding-top:6px;color:{TOKENS["muted"]};font-size:13px;">'
                f'Página {page} de {total_pages} · {total} obras</div>',
                unsafe_allow_html=True,
            )
        with nav_right:
            if st.button("Siguiente", disabled=(page >= total_pages), use_container_width=True):
                st.session_state["gallery_page"] = min(total_pages, page + 1)
                st.rerun()

    if not page_items:
        st.info("No se encontraron obras para el filtro seleccionado.")
        return

    cols_per_row = 3
    for row_start in range(0, len(page_items), cols_per_row):
        cols = st.columns(cols_per_row)
        for col_idx, item in enumerate(page_items[row_start : row_start + cols_per_row]):
            art_id = int(item["id"])
            is_selected = active_reference() is None and art_id == int(st.session_state["selected_artwork_id"])
            with cols[col_idx]:
                with st.container(border=True):
                    thumb = get_thumbnail_path(art_id)
                    st.markdown(
                        render_gallery_thumbnail_html(thumb, alt=str(item.get("title") or "Artwork")),
                        unsafe_allow_html=True,
                    )

                    title_txt = str(item.get("title") or "Untitled")
                    if len(title_txt) > 54:
                        title_txt = f"{title_txt[:51]}..."
                    st.markdown(
                        f'<div class="pf-gallery-title">{title_txt}</div>',
                        unsafe_allow_html=True,
                    )
                    year = item.get("creation_date_earliest")
                    year_str = str(year) if year is not None else "s/f"
                    dept_str = item.get("department") or "Sin departamento"
                    wcag_ok = item.get("wcag_accessible")
                    max_c = item.get("max_contrast_ratio")
                    ratio_txt = f"{float(max_c):.2f}:1" if max_c is not None else "N/A"
                    if wcag_ok:
                        wcag_badge = f'<span class="pf-badge pf-badge-ok">Compatible estricta · {ratio_txt}</span>'
                    else:
                        wcag_badge = f'<span class="pf-badge pf-badge-warn">Requiere modo flexible · {ratio_txt}</span>'
                    st.markdown(
                        f'<div class="pf-gallery-meta">'
                        f'CMA {art_id} · {item.get("accession_number", "")}<br>'
                        f'{item.get("artist", "Unknown")}<br>'
                        f'{dept_str} · {year_str} · CC0'
                        f'</div>'
                        f'<div style="margin:6px 0 10px 0;">{wcag_badge}</div>',
                        unsafe_allow_html=True,
                    )
                    btn_label = "Seleccionada" if is_selected else "Seleccionar obra"
                    if st.button(
                        btn_label,
                        key=f"select_art_{art_id}",
                        type="primary" if is_selected else "secondary",
                        disabled=is_selected,
                        use_container_width=True,
                    ):
                        use_catalogue()
                        st.session_state["selected_artwork_id"] = art_id
                        st.session_state["selected_artwork_title"] = item["title"]
                        st.rerun()


def _render_palette_inspector() -> None:
    st.markdown(
        render_page_header(
            "02 · INSPECTOR CROMÁTICO Y WCAG",
            "Palette Inspector",
            "Muestras K-means (k=5), roles semánticos y matriz de contraste WCAG 2.1 sobre los 20 pares ordenados.",
        ),
        unsafe_allow_html=True,
    )

    reference = active_reference()
    if reference:
        show_private_palette(reference)
        return
    palette_data, contrast_data = _load_active_artwork_bundle()
    if not palette_data or not contrast_data:
        return

    art_id = int(palette_data["id"])
    col_thumb, col_meta = st.columns([1, 2])
    with col_thumb:
        thumb = get_thumbnail_path(art_id)
        if thumb is not None:
            st.image(str(thumb), use_container_width=True)
        else:
            st.info("Miniatura local no encontrada en cache/.")
    with col_meta:
        st.subheader(palette_data["title"])
        st.write(f"**Artista:** {palette_data['artist']}")
        year = palette_data.get("creation_date_earliest")
        st.write(
            f"**CMA ID:** {art_id} · **Accesión:** {palette_data['accession_number']} · "
            f"**Año:** {year if year is not None else 'No registrado'} · "
            f"**Licencia:** {palette_data['license']}"
        )
        st.write(
            f"**Departamento:** {palette_data.get('department') or 'No especificado'} · "
            f"**Cultura:** {palette_data.get('culture') or 'No especificada'}"
        )

        roles = palette_data["roles"]
        r1, r2, r3 = st.columns(3)
        r1.metric("Rol Dark", roles["dark"])
        r2.metric("Rol Light", roles["light"])
        r3.metric("Rol Accent", roles["accent"])

    palette = palette_data["palette"]
    show_palette_swatches(palette)

    st.divider()
    st.markdown("**Compatibilidad WCAG 2.1 (umbral mínimo 4.5:1)**")
    accessible = bool(contrast_data["accessible"])
    max_ratio = float(contrast_data["max_ratio"])
    best_pair = contrast_data.get("best_pair")
    func_roles = contrast_data.get("functional_roles")

    c1, c2, c3 = st.columns(3)
    c1.metric("Estado WCAG AA", "Compatible" if accessible else "Incompatible")
    c2.metric("Contraste máximo", f"{max_ratio:.2f}:1")
    if best_pair:
        c3.metric("Mejor par (BG / FG)", f"{best_pair['bg']} / {best_pair['fg']}")
    else:
        c3.metric("Mejor par", "N/A")

    if accessible and func_roles:
        st.success(
            f"Roles funcionales asignados: surface={func_roles.get('surface')}, "
            f"text_on_surface={func_roles.get('text_on_surface')}, "
            f"primary={func_roles.get('primary')}, "
            f"text_on_primary={func_roles.get('text_on_primary')}."
        )
    else:
        st.warning(
            f"Ninguno de los 20 pares ordenados alcanza 4.5:1 (máximo observado: {max_ratio:.2f}:1). "
            "La generación estricta de Game Themes y Game Asset Kit permanecerá deshabilitada para esta obra."
        )

    hex_list, matrix_rows = build_contrast_matrix(palette, contrast_data["pairs"])
    st.markdown("**Matriz de contraste 5×5 (20 pares ordenados de `/contrast`)**")
    st.markdown(render_contrast_matrix_html(hex_list, matrix_rows), unsafe_allow_html=True)


def _get_or_render_asset(cache_key: str, fetcher) -> bytes | None:
    cache: dict[str, bytes] = st.session_state["render_cache"]
    if cache_key in cache:
        return cache[cache_key]
    try:
        with st.spinner("Generando recurso en FastAPI..."):
            data = fetcher()
        if len(data) > 16 * 2**20:
            return data
        while cache and (len(cache) >= 12 or sum(map(len, cache.values())) + len(data) > 16 * 2**20):
            del cache[next(iter(cache))]
        cache[cache_key] = data
        return data
    except ApiClientError as exc:
        _render_api_error(exc, cache_key)
        return None


def _render_game_themes() -> None:
    st.markdown(
        render_page_header(
            "03 · PANTALLAS ESTRICTAS (5 COLORES)",
            "Game Themes",
            "Generación bajo demanda de Title Screen y HUD (1920×1080) usando únicamente los 5 colores exactos de la obra.",
        ),
        unsafe_allow_html=True,
    )

    reference = active_reference()
    if reference:
        show_reference_resources(_get_client(), reference, ("title", "hud"), "ref_themes")
        return
    palette_data, contrast_data = _load_active_artwork_bundle()
    if not palette_data or not contrast_data:
        return

    art_id = int(palette_data["id"])
    accessible = bool(contrast_data["accessible"])
    max_ratio = float(contrast_data["max_ratio"])
    mode = str(st.session_state["generation_mode"])
    can_generate = accessible or (mode == "flexible")

    col_info, col_var = st.columns([2, 1])
    with col_info:
        st.write(f"**Obra activa:** {format_artwork_label(palette_data)} · **{MODE_LABELS[mode]}**")
        st.markdown(render_swatch_strip(palette_data["palette"]), unsafe_allow_html=True)
    with col_var:
        variant = _pick_catalogue_variant("Dirección artística", "themes_variant_select")

    if not accessible and mode == "strict":
        st.info(
            f"La paleta de esta obra alcanza un contraste máximo de {max_ratio:.2f}:1 (< 4.5:1) y no es compatible "
            "con la generación estricta de 5 colores. Puedes activar **Flexible — Creative Mode** o elegir otra obra en Art Gallery."
        )
        st.button("Activar Flexible — Creative Mode", key="btn_enable_flex_themes", on_click=_enable_flexible_mode)
    elif not accessible and mode == "flexible":
        st.info(
            f"Modo flexible activo (contraste original {max_ratio:.2f}:1): se conservan los 5 colores de la obra "
            "y se habilita negro/blanco auxiliar exclusivamente en textos para garantizar >= 4.5:1."
        )

    client = _get_client()
    col_title, col_hud = st.columns(2)

    with col_title:
        st.markdown("**Title Screen (1920×1080)**")
        title_key = f"theme_title:{art_id}:{variant}:{mode}"
        if st.button(
            "Generar Title Screen",
            key="btn_gen_title",
            disabled=not can_generate,
            use_container_width=True,
        ):
            title_bytes = _get_or_render_asset(
                title_key,
                lambda: client.get_theme_png(art_id, screen="title", variant=variant, mode=mode),
            )
        else:
            title_bytes = st.session_state["render_cache"].get(title_key)
        if title_bytes:
            st.image(title_bytes, caption=f"Title Screen · {variant} ({mode})", use_container_width=True)
            st.download_button(
                "Descargar Title PNG",
                data=title_bytes,
                file_name=build_asset_filename(art_id, variant, "title.png", mode=mode),
                mime="image/png",
                use_container_width=True,
            )

    with col_hud:
        st.markdown("**HUD Screen (1920×1080)**")
        hud_key = f"theme_hud:{art_id}:{variant}:{mode}"
        if st.button(
            "Generar HUD Screen",
            key="btn_gen_hud",
            disabled=not can_generate,
            use_container_width=True,
        ):
            hud_bytes = _get_or_render_asset(
                hud_key,
                lambda: client.get_theme_png(art_id, screen="hud", variant=variant, mode=mode),
            )
        else:
            hud_bytes = st.session_state["render_cache"].get(hud_key)
        if hud_bytes:
            st.image(hud_bytes, caption=f"HUD Screen · {variant} ({mode})", use_container_width=True)
            st.download_button(
                "Descargar HUD PNG",
                data=hud_bytes,
                file_name=build_asset_filename(art_id, variant, "hud.png", mode=mode),
                mime="image/png",
                use_container_width=True,
            )


def _render_game_asset_kit() -> None:
    st.markdown(
        render_page_header(
            "04 · CREATIVE STUDIO · KIT DE ASSETS",
            "Game Asset Kit",
            "Previsualización bajo demanda y exportación ZIP determinista (card, loading, components, manifest.json y credits.json).",
        ),
        unsafe_allow_html=True,
    )

    reference = active_reference()
    if reference:
        show_reference_resources(_get_client(), reference, ("card", "loading", "components", "kit"), "ref_kit")
        return
    palette_data, contrast_data = _load_active_artwork_bundle()
    if not palette_data or not contrast_data:
        return

    art_id = int(palette_data["id"])
    accessible = bool(contrast_data["accessible"])
    max_ratio = float(contrast_data["max_ratio"])
    mode = str(st.session_state["generation_mode"])
    can_generate = accessible or (mode == "flexible")

    col_meta, col_var = st.columns([2, 1])
    with col_meta:
        st.write(f"**Obra activa:** {format_artwork_label(palette_data)} · **{MODE_LABELS[mode]}**")
        st.caption(
            f"Contraste máximo verificado: {max_ratio:.2f}:1 · "
            f"Estado: {'Apto para generación estricta' if accessible else 'Requiere modo flexible (< 4.5:1)'}"
        )
    with col_var:
        variant = _pick_catalogue_variant("Variante del kit", "kit_variant_select")

    if not accessible and mode == "strict":
        st.info(
            f"Exportación estricta deshabilitada: ningún par de los 5 colores alcanza 4.5:1 (máximo {max_ratio:.2f}:1). "
            "Activa **Flexible — Creative Mode** para habilitar texto auxiliar accesible o selecciona otra obra."
        )
        st.button("Activar Flexible — Creative Mode", key="btn_enable_flex_kit", on_click=_enable_flexible_mode)
    elif not accessible and mode == "flexible":
        st.info(
            f"Modo flexible activo (contraste original {max_ratio:.2f}:1): el manifiesto del ZIP registrará "
            "los colores auxiliares empleados y conservará la paleta original de 5 colores."
        )

    client = _get_client()

    zip_key = f"kit_zip:{art_id}:{variant}:{mode}"
    col_zip_btn, col_zip_dl = st.columns(2)
    with col_zip_btn:
        if st.button(
            "Preparar paquete ZIP completo",
            key="btn_gen_zip",
            type="primary",
            disabled=not can_generate,
            use_container_width=True,
        ):
            zip_bytes = _get_or_render_asset(
                zip_key,
                lambda: client.get_assets_zip(art_id, variant=variant, mode=mode),
            )
        else:
            zip_bytes = st.session_state["render_cache"].get(zip_key)
    with col_zip_dl:
        if zip_bytes:
            st.download_button(
                f"Descargar ZIP ({len(zip_bytes) / 1024:.1f} KB)",
                data=zip_bytes,
                file_name=build_asset_filename(art_id, variant, "kit.zip", mode=mode),
                mime="application/zip",
                use_container_width=True,
            )
        else:
            st.caption("Haz clic en 'Preparar paquete ZIP completo' para habilitar la descarga.")

    st.divider()
    cols = st.columns(3)
    for idx, kind in enumerate(("card", "loading", "components")):
        spec = ASSET_SPECS[kind]
        asset_key = f"asset_{kind}:{art_id}:{variant}:{mode}"
        with cols[idx]:
            with st.container(border=True):
                st.markdown(f"**{spec['label']}**")
                st.caption(f"{spec['dimensions']} · {spec['format']}")
                st.caption(spec["description"])
                if st.button(
                    f"Generar {spec['label']}",
                    key=f"btn_asset_{kind}",
                    disabled=not can_generate,
                    use_container_width=True,
                ):
                    asset_bytes = _get_or_render_asset(
                        asset_key,
                        lambda k=kind: client.get_asset_png(art_id, kind=k, variant=variant, mode=mode),
                    )
                else:
                    asset_bytes = st.session_state["render_cache"].get(asset_key)
                if asset_bytes:
                    st.image(asset_bytes, use_container_width=True)
                    st.download_button(
                        f"Descargar {kind}.png",
                        data=asset_bytes,
                        file_name=build_asset_filename(art_id, variant, f"{kind}.png", mode=mode),
                        mime="image/png",
                        use_container_width=True,
                    )


def _render_prediction_lab() -> None:
    st.markdown(
        render_page_header(
            "05 · LABORATORIO ML EXPERIMENTAL",
            "Prediction Lab",
            "Inferencia de época y departamento a partir de 5 colores HEX y sus proporciones mediante POST /v1/predictions.",
        ),
        unsafe_allow_html=True,
    )

    reference = active_reference()
    if reference:
        show_private_prediction(_get_client(), reference)
        return
    st.warning(
        "Advertencia metodológica: los modelos (RandomForestRegressor y LogisticRegression) son experimentales. "
        "El color por sí solo es una señal débil para estimar año de creación o departamento museográfico; "
        "los resultados no constituyen atribución histórica."
    )

    palette_data, _ = _load_active_artwork_bundle()
    if not palette_data:
        return

    default_colors = [str(item["hex"]).upper() for item in palette_data["palette"]]
    default_shares = [round(float(item["share"]), 4) for item in palette_data["palette"]]

    mode = st.radio(
        "Origen de la paleta de entrada",
        ("Usar paleta de la obra seleccionada", "Ingresar 5 colores personalizados"),
        horizontal=True,
    )

    colors_input: list[str] = list(default_colors)
    shares_input: list[float] = list(default_shares)

    if mode == "Usar paleta de la obra seleccionada":
        st.write(f"**Obra base:** {format_artwork_label(palette_data)}")
        st.markdown(render_swatch_strip(palette_data["palette"]), unsafe_allow_html=True)
    else:
        st.caption("Edita los 5 códigos #RRGGBB y sus proporciones (suma permitida: 0.95 a 1.05).")
        edit_cols = st.columns(5)
        colors_input = []
        shares_input = []
        for idx in range(5):
            with edit_cols[idx]:
                c_val = st.text_input(
                    f"HEX {idx + 1}",
                    value=default_colors[idx],
                    key=f"pred_hex_{palette_data['id']}_{idx}",
                )
                s_val = st.number_input(
                    f"Share {idx + 1}",
                    min_value=0.0,
                    max_value=1.0,
                    value=float(default_shares[idx]),
                    step=0.01,
                    format="%.4f",
                    key=f"pred_share_{palette_data['id']}_{idx}",
                )
                colors_input.append(c_val)
                shares_input.append(float(s_val))

    is_valid, val_errors, normalized_colors = validate_custom_palette_input(
        colors_input, shares_input
    )
    total_share = sum(shares_input)
    st.caption(f"Suma actual de proporciones: {total_share:.4f}")
    for err in val_errors:
        st.error(err)

    if st.button(
        "Ejecutar predicción",
        type="primary",
        disabled=not is_valid,
    ):
        sig = (tuple(normalized_colors), tuple(round(s, 6) for s in shares_input))
        if st.session_state.get("prediction_signature") != sig:
            try:
                with st.spinner("Consultando modelos en FastAPI..."):
                    res = _get_client().predict(normalized_colors, shares_input)
                st.session_state["prediction_result"] = res
                st.session_state["prediction_signature"] = sig
            except ApiClientError as exc:
                _render_api_error(exc, "prediction_post")

    result = st.session_state.get("prediction_result")
    if result:
        st.divider()
        m1, m2, m3 = st.columns(3)
        m1.metric("Año predicho (aprox.)", f"{float(result['predicted_year']):.1f}")
        m2.metric("Departamento predicho", result["predicted_department"])
        m3.metric("Versión de modelos", result["model_version"])

        probs = result.get("department_probabilities", {})
        if probs:
            st.markdown("**Probabilidades por departamento**")
            sorted_probs = sorted(probs.items(), key=lambda kv: kv[1], reverse=True)
            for dept, prob in sorted_probs:
                p_col1, p_col2 = st.columns([2, 3])
                p_col1.write(f"{dept}")
                p_col2.progress(min(1.0, max(0.0, float(prob))), text=f"{float(prob) * 100:.1f}%")


def _render_print_studio() -> None:
    st.markdown(
        render_page_header(
            "06 · IMPRESIÓN EDITORIAL A4 Y POSTER BÁSICO",
            "Print Studio",
            "Generación, previsualización y descarga de posters editoriales A4 a 300 DPI (2480×3508) y poster básico (1240×1754).",
        ),
        unsafe_allow_html=True,
    )

    reference = active_reference()
    if reference:
        show_reference_resources(_get_client(), reference, ("poster", "print"), "ref_print")
        return
    palette_data, _ = _load_active_artwork_bundle()
    if not palette_data:
        return

    art_id = int(palette_data["id"])
    col_info, col_var = st.columns([2, 1])
    with col_info:
        st.write(f"**Obra activa:** {format_artwork_label(palette_data)}")
        st.caption(
            "Nota técnica: los 300 DPI definen la densidad física de impresión para formato A4 (2480×3508 px); "
            "no incrementan el detalle nativo de la imagen fuente."
        )
    with col_var:
        variant = _pick_catalogue_variant("Dirección editorial A4", "print_variant_select")

    client = _get_client()
    col_a4, col_basic = st.columns(2)

    with col_a4:
        with st.container(border=True):
            st.markdown("**Poster Editorial A4 · 300 DPI (2480×3508)**")
            st.caption(f"Composición editorial diferenciada: {VARIANT_DESCRIPTIONS[variant]}")
            print_key = f"poster_print_a4:{art_id}:{variant}"
            if st.button(
                "Generar Poster A4 (300 DPI)",
                key="btn_gen_print_a4",
                type="primary",
                use_container_width=True,
            ):
                print_bytes = _get_or_render_asset(
                    print_key,
                    lambda: client.get_print_png(art_id, variant=variant),
                )
            else:
                print_bytes = st.session_state["render_cache"].get(print_key)
            if print_bytes:
                st.image(
                    print_bytes,
                    caption=f"Poster A4 300 DPI · {variant} · CMA {art_id}",
                    use_container_width=True,
                )
                st.caption(f"2480 × 3508 px · 300 DPI · PNG · {len(print_bytes) / 1024:.1f} KB")
                st.download_button(
                    "Descargar Poster A4 PNG (300 DPI)",
                    data=print_bytes,
                    file_name=f"paletteforge_{art_id}_{variant.lower()}_print_a4.png",
                    mime="image/png",
                    use_container_width=True,
                )

    with col_basic:
        with st.container(border=True):
            st.markdown("**Poster Cromático Básico (1240×1754)**")
            st.caption("Lámina base de la colección con muestras HEX, proporciones y créditos CC0.")
            poster_key = f"poster_basic:{art_id}"
            if st.button(
                "Generar Poster Básico (1240×1754)",
                key="btn_gen_poster_basic",
                use_container_width=True,
            ):
                poster_bytes = _get_or_render_asset(poster_key, lambda: client.get_poster_png(art_id))
            else:
                poster_bytes = st.session_state["render_cache"].get(poster_key)
            if poster_bytes:
                st.image(
                    poster_bytes,
                    caption=f"Poster básico · CMA {art_id}",
                    use_container_width=True,
                )
                st.caption(f"1240 × 1754 px · PNG · {len(poster_bytes) / 1024:.1f} KB")
                st.download_button(
                    "Descargar Poster Básico PNG",
                    data=poster_bytes,
                    file_name=f"paletteforge_{art_id}_poster.png",
                    mime="image/png",
                    use_container_width=True,
                )


def _render_about_credits() -> None:
    st.markdown(
        render_page_header(
            "07 · DOCUMENTACIÓN Y PROCEDENCIA",
            "About & Credits",
            "Créditos CC0 del Cleveland Museum of Art, metodología técnica y limitaciones del sistema.",
        ),
        unsafe_allow_html=True,
    )

    col_a, col_b = st.columns(2)
    with col_a:
        with st.container(border=True):
            st.markdown("**Fuente de datos y licencia CC0**")
            st.write(
                "Las 400 pinturas provienen del **Cleveland Museum of Art Open Access API**, "
                "verificadas registro por registro con estado `share_license_status == CC0`. "
                "Las tipografías incluidas en el motor gráfico cuentan con licencias libres (OFL / Apache / GPL+FE) en `resources/fonts/`."
            )
        with st.container(border=True):
            st.markdown("**Direcciones artísticas aprobadas**")
            for item in SHOWCASE_ARTWORKS:
                st.write(f"- **{item['variant']}** (`CMA {item['id']}`): *{item['title']}* — Universo `{item['universe']}`")

    with col_b:
        with st.container(border=True):
            st.markdown("**Metodología cromática y ML**")
            st.write(
                "1. Reducción a 80 px de ancho y clustering **K-means (k=5, semilla 42)**.\n"
                "2. Extracción de **38 features** (RGB, HSV, share y estadísticas ponderadas).\n"
                "3. Evaluación WCAG 2.1 sobre los **20 pares ordenados** (umbral mínimo 4.5:1).\n"
                "4. Regresión (`RandomForestRegressor`) y clasificación (`LogisticRegression`) con CV de 5 folds."
            )
        with st.container(border=True):
            st.markdown("**Limitaciones técnicas**")
            st.write(
                "- Los centros de K-means promedian píxeles y pueden atenuar colores vívidos.\n"
                "- El color aislado tiene poder predictivo limitado sobre año y departamento.\n"
                "- Las obras cuya paleta no alcanza 4.5:1 tienen bloqueada la generación estricta."
            )


def main() -> None:
    st.set_page_config(
        page_title="Palette Forge Studio",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _init_session_state()
    st.markdown(get_studio_css(), unsafe_allow_html=True)

    active_module = _render_sidebar()

    if active_module == "Art Gallery":
        _render_art_gallery()
    elif active_module == "Reference Studio":
        render_reference_studio(_get_client())
    elif active_module == "Palette Inspector":
        _render_palette_inspector()
    elif active_module == "Game Themes":
        _render_game_themes()
    elif active_module == "Game Asset Kit":
        _render_game_asset_kit()
    elif active_module == "Prediction Lab":
        _render_prediction_lab()
    elif active_module == "Print Studio":
        _render_print_studio()
    elif active_module == "About & Credits":
        _render_about_credits()


if __name__ == "__main__":
    main()
