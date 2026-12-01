"""Bounded local CSS and HTML component builders for Palette Forge Studio."""

from __future__ import annotations

import base64
import html
from pathlib import Path
from typing import Any

TOKENS: dict[str, str] = {
    "canvas": "#101214",
    "surface": "#191C20",
    "surface_raised": "#24282D",
    "border": "#353B43",
    "text": "#F1EEE8",
    "muted": "#B1B6BF",
    "accent": "#E5B77C",
    "accent_text": "#171411",
    "error": "#F3A7A1",
    "success": "#A7D3B5",
}


def get_studio_css() -> str:
    """Return bounded local CSS aligned with design/tokens.json."""
    return f"""
<style>
    .stApp {{
        background-color: {TOKENS["canvas"]};
        color: {TOKENS["text"]};
    }}
    section[data-testid="stSidebar"] {{
        background-color: {TOKENS["surface"]};
        border-right: 1px solid {TOKENS["border"]};
    }}
    .pf-header {{
        border-bottom: 1px solid {TOKENS["border"]};
        padding-bottom: 16px;
        margin-bottom: 24px;
    }}
    .pf-kicker {{
        font-family: monospace;
        font-size: 12px;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: {TOKENS["accent"]};
        margin-bottom: 4px;
    }}
    .pf-title {{
        font-family: Georgia, "Times New Roman", serif;
        font-size: 32px;
        font-weight: 600;
        color: {TOKENS["text"]};
        line-height: 1.15;
        margin: 0;
    }}
    .pf-subtitle {{
        font-size: 14px;
        color: {TOKENS["muted"]};
        margin-top: 6px;
    }}
    .pf-panel {{
        background-color: {TOKENS["surface"]};
        border: 1px solid {TOKENS["border"]};
        border-radius: 6px;
        padding: 16px;
        margin-bottom: 16px;
    }}
    .pf-panel-raised {{
        background-color: {TOKENS["surface_raised"]};
        border: 1px solid {TOKENS["border"]};
        border-radius: 6px;
        padding: 14px;
        margin-bottom: 12px;
    }}
    .pf-mono {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 13px;
    }}
    .pf-badge {{
        display: inline-block;
        padding: 2px 8px;
        border-radius: 4px;
        font-family: monospace;
        font-size: 12px;
        border: 1px solid {TOKENS["border"]};
        background-color: {TOKENS["surface_raised"]};
        color: {TOKENS["text"]};
    }}
    .pf-badge-ok {{
        border-color: {TOKENS["success"]};
        color: {TOKENS["success"]};
    }}
    .pf-badge-fail {{
        border-color: {TOKENS["error"]};
        color: {TOKENS["error"]};
    }}
    .pf-badge-accent {{
        border-color: {TOKENS["accent"]};
        color: {TOKENS["accent"]};
    }}
    .pf-badge-warn {{
        border-color: #C9975B;
        color: #E5B77C;
    }}
    .pf-swatch-strip {{
        display: flex;
        width: 100%;
        height: 36px;
        border-radius: 4px;
        overflow: hidden;
        border: 1px solid {TOKENS["border"]};
        margin: 12px 0 16px 0;
    }}
    .pf-matrix-table {{
        width: 100%;
        border-collapse: collapse;
        font-family: monospace;
        font-size: 12px;
        margin-top: 8px;
    }}
    .pf-matrix-table th, .pf-matrix-table td {{
        border: 1px solid {TOKENS["border"]};
        padding: 8px 6px;
        text-align: center;
    }}
    .pf-matrix-table th {{
        background-color: {TOKENS["surface_raised"]};
        color: {TOKENS["text"]};
    }}
    .pf-gallery-meta {{
        font-size: 12px;
        color: {TOKENS["muted"]};
        line-height: 1.4;
        min-height: 52px;
    }}
    .pf-gallery-title {{
        font-family: Georgia, "Times New Roman", serif;
        font-size: 15px;
        color: {TOKENS["text"]};
        font-weight: 600;
        margin: 8px 0 4px 0;
        line-height: 1.25;
    }}
    .pf-thumb-box {{
        height: 210px;
        width: 100%;
        display: flex;
        align-items: center;
        justify-content: center;
        background-color: {TOKENS["canvas"]};
        border: 1px solid {TOKENS["border"]};
        border-radius: 4px;
        overflow: hidden;
        margin-bottom: 8px;
    }}
    .pf-thumb-box img {{
        max-width: 100%;
        max-height: 100%;
        object-fit: contain;
        display: block;
    }}
    button[kind="primary"]:not(:disabled),
    button[data-testid="stBaseButton-primary"]:not(:disabled) {{
        background-color: {TOKENS["accent"]} !important;
        color: {TOKENS["canvas"]} !important;
        border-color: {TOKENS["accent"]} !important;
        font-weight: 600 !important;
    }}
    button[kind="primary"]:not(:disabled) p,
    button[data-testid="stBaseButton-primary"]:not(:disabled) p {{
        color: {TOKENS["canvas"]} !important;
    }}
    button:disabled,
    button[disabled],
    button[kind="primary"]:disabled,
    button[kind="secondary"]:disabled,
    button[data-testid="stBaseButton-primary"]:disabled,
    button[data-testid="stBaseButton-secondary"]:disabled {{
        background-color: {TOKENS["surface_raised"]} !important;
        color: #7D8490 !important;
        border-color: {TOKENS["border"]} !important;
        cursor: not-allowed !important;
        opacity: 0.72 !important;
        box-shadow: none !important;
        transform: none !important;
    }}
    button:disabled:hover,
    button[disabled]:hover,
    button[kind="primary"]:disabled:hover,
    button[data-testid="stBaseButton-primary"]:disabled:hover {{
        background-color: {TOKENS["surface_raised"]} !important;
        color: #7D8490 !important;
        border-color: {TOKENS["border"]} !important;
        cursor: not-allowed !important;
    }}
    button:disabled p,
    button[disabled] p,
    button[kind="primary"]:disabled p,
    button[data-testid="stBaseButton-primary"]:disabled p {{
        color: #7D8490 !important;
    }}
</style>
"""


def render_page_header(kicker: str, title: str, subtitle: str) -> str:
    """Render editorial page header HTML."""
    return (
        '<div class="pf-header">'
        f'<div class="pf-kicker">{html.escape(kicker)}</div>'
        f'<h1 class="pf-title">{html.escape(title)}</h1>'
        f'<div class="pf-subtitle">{html.escape(subtitle)}</div>'
        "</div>"
    )


def render_swatch_strip(palette: list[dict[str, Any]]) -> str:
    """Render proportional 5-color strip HTML."""
    segments = []
    for item in palette:
        hex_code = html.escape(str(item["hex"]).upper())
        pct = max(1.0, float(item["share"]) * 100.0)
        segments.append(
            f'<div title="{hex_code} ({pct:.1f}%)" '
            f'style="width:{pct:.3f}%; background-color:{hex_code}; height:100%;"></div>'
        )
    return f'<div class="pf-swatch-strip">{"".join(segments)}</div>'


def render_contrast_matrix_html(
    hex_list: list[str],
    matrix_rows: list[list[dict[str, Any]]],
) -> str:
    """Render 5x5 WCAG contrast matrix HTML table."""
    header_cells = ['<th>BG \\ FG</th>']
    for fg_hex in hex_list:
        safe_hex = html.escape(fg_hex)
        header_cells.append(
            f'<th><span style="display:inline-block;width:10px;height:10px;'
            f'background:{safe_hex};border:1px solid {TOKENS["border"]};'
            f'vertical-align:middle;margin-right:4px;"></span>{safe_hex}</th>'
        )
    thead = f"<thead><tr>{''.join(header_cells)}</tr></thead>"

    body_rows = []
    for row_idx, bg_hex in enumerate(hex_list):
        safe_bg = html.escape(bg_hex)
        cells = [
            f'<th><span style="display:inline-block;width:10px;height:10px;'
            f'background:{safe_bg};border:1px solid {TOKENS["border"]};'
            f'vertical-align:middle;margin-right:4px;"></span>{safe_bg}</th>'
        ]
        for col_idx in range(len(hex_list)):
            cell = matrix_rows[row_idx][col_idx]
            if cell["is_diagonal"]:
                cells.append(
                    f'<td style="background:{TOKENS["canvas"]};color:{TOKENS["muted"]};">—</td>'
                )
            else:
                ratio = float(cell["ratio"])
                passes = bool(cell["passes_aa"])
                badge_color = TOKENS["success"] if passes else TOKENS["muted"]
                bg_tint = TOKENS["surface_raised"] if passes else TOKENS["surface"]
                status = "AA" if passes else "NO"
                cells.append(
                    f'<td style="background:{bg_tint};color:{badge_color};">'
                    f'{ratio:.2f}:1<br><span style="font-size:10px;">{status}</span></td>'
                )
        body_rows.append(f"<tr>{''.join(cells)}</tr>")

    return f'<table class="pf-matrix-table">{thead}<tbody>{"".join(body_rows)}</tbody></table>'


def render_gallery_thumbnail_html(thumb_path: Path | None, alt: str = "Artwork") -> str:
    """Render a homogeneous 210px-tall thumbnail box preserving original aspect ratio."""
    if thumb_path is None or not thumb_path.is_file():
        return (
            f'<div class="pf-thumb-box">'
            f'<span style="font-size:12px;color:{TOKENS["muted"]};">Miniatura no disponible</span>'
            f"</div>"
        )
    encoded = base64.b64encode(thumb_path.read_bytes()).decode("ascii")
    safe_alt = html.escape(alt)
    return (
        f'<div class="pf-thumb-box">'
        f'<img src="data:image/jpeg;base64,{encoded}" alt="{safe_alt}" />'
        f"</div>"
    )
