"""Shared five-swatch presentation for both creative sources."""

from __future__ import annotations

import re
from typing import Any

import streamlit as st

from studio.styles import TOKENS, render_swatch_strip


def show_palette_swatches(palette: list[dict[str, Any]]) -> None:
    if len(palette) != 5 or not all(re.fullmatch(r"#[0-9A-F]{6}", c["hex"]) for c in palette):
        st.error("La API devolvió una paleta inválida.")
        return
    st.markdown("**Tira proporcional y muestras exactas**")
    st.markdown(render_swatch_strip(palette), unsafe_allow_html=True)
    for column, swatch in zip(st.columns(5), palette):
        with column, st.container(border=True):
            hex_code = swatch["hex"]
            r, g, b = swatch["rgb"]
            st.markdown(
                f'<div style="height:56px;background:{hex_code};border-radius:4px;'
                f'border:1px solid {TOKENS["border"]};margin-bottom:8px;"></div>',
                unsafe_allow_html=True,
            )
            st.markdown(f"**`{hex_code}`**")
            st.caption(f"RGB ({r}, {g}, {b})")
            st.caption(f"Proporción: {float(swatch['share']):.2%}")
