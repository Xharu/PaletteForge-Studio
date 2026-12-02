"""Pure presentation, validation, and formatting helpers for Palette Forge Studio."""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

from app.art_directions import ART_DIRECTIONS

REPO_ROOT: Path = Path(__file__).resolve().parent.parent
DEFAULT_CACHE_DIR: Path = REPO_ROOT / "cache"
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

STYLE_VARIANTS: tuple[str, ...] = tuple(ART_DIRECTIONS)
GENERATION_MODES: tuple[str, ...] = ("strict", "flexible")

MODE_LABELS: dict[str, str] = {
    "strict": "Strict — Academic Mode",
    "flexible": "Flexible — Creative Mode",
}

ACCESSIBILITY_FILTER_OPTIONS: dict[str, str] = {
    "all": "Todas las obras",
    "compatible": "Compatibles con videojuegos",
    "flexible": "Requieren modo flexible",
}

VARIANT_DESCRIPTIONS: dict[str, str] = {
    "NOCTURNE": "Fantasía oscura, arquitectura gótica y reliquias (VESPERA: NOCTURNE).",
    "ATLAS": "Exploración, naturaleza y cartografía topográfica (HORIZON ATLAS).",
    "ORBIT": "Ciencia ficción, telemetría y geometría orbital (ORBIT // VECTOR 09).",
    "SYNAPSE": "Distopía urbana, circuitos y bloques asimétricos (SYNAPSE // NEURAL DISTRICT).",
    "ELYSIUM": "Fantasía contemplativa, arcos lunares y brotes (ELYSIUM — BEYOND THE VEIL).",
}

SHOWCASE_ARTWORKS: list[dict[str, Any]] = [
    {
        "id": 112626,
        "variant": "NOCTURNE",
        "title": "The Supper at Emmaus",
        "universe": "VESPERA: NOCTURNE",
    },
    {
        "id": 141168,
        "variant": "ATLAS",
        "title": "Panoramic View of the Alps, Les Dents du Midi",
        "universe": "HORIZON ATLAS",
    },
    {
        "id": 135420,
        "variant": "ORBIT",
        "title": "Morning Glory with Black",
        "universe": "ORBIT // VECTOR 09",
    },
]

ASSET_SPECS: dict[str, dict[str, str]] = {
    "card": {
        "label": "Inventory Card",
        "dimensions": "512 x 768 px",
        "format": "PNG RGBA (fondo transparente)",
        "description": "Marco de carta de inventario con emblema geométrico y atributos.",
    },
    "loading": {
        "label": "Loading Screen",
        "dimensions": "1920 x 1080 px",
        "format": "PNG RGB",
        "description": "Pantalla de carga con emblema central, barra demostrativa al 72% y consejo.",
    },
    "components": {
        "label": "Component Atlas",
        "dimensions": "1024 x 1024 px",
        "format": "PNG RGBA (fondo transparente)",
        "description": "Atlas de botones, panel, barra de progreso e iconos vectoriales.",
    },
}


def get_thumbnail_path(
    artwork_id: int,
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> Path | None:
    """Return local cached thumbnail path if it exists, otherwise None."""
    candidate = Path(cache_dir) / f"{int(artwork_id)}.jpg"
    return candidate if candidate.is_file() else None


def format_artwork_label(artwork: dict[str, Any]) -> str:
    """Format concise human-readable artwork identifier."""
    art_id = artwork.get("id", "?")
    title = str(artwork.get("title") or "Untitled").strip()
    if len(title) > 58:
        title = f"{title[:55]}..."
    return f"CMA {art_id} — {title}"


def build_contrast_matrix(
    palette: list[dict[str, Any]],
    pairs: list[dict[str, Any]],
) -> tuple[list[str], list[list[dict[str, Any]]]]:
    """Build a 5x5 WCAG contrast matrix from palette swatches and 20 ordered API pairs."""
    hex_list = [str(item["hex"]).upper() for item in palette]
    lookup: dict[tuple[str, str], dict[str, Any]] = {
        (str(pair["bg"]).upper(), str(pair["fg"]).upper()): pair for pair in pairs
    }

    rows: list[list[dict[str, Any]]] = []
    for bg_hex in hex_list:
        row: list[dict[str, Any]] = []
        for fg_hex in hex_list:
            if bg_hex == fg_hex:
                row.append({"ratio": 1.0, "passes_aa": False, "is_diagonal": True})
            else:
                pair = lookup.get((bg_hex, fg_hex))
                ratio = float(pair["ratio"]) if pair is not None else 1.0
                passes = bool(pair["passes_aa"]) if pair is not None else False
                row.append({"ratio": ratio, "passes_aa": passes, "is_diagonal": False})
        rows.append(row)
    return hex_list, rows


def validate_custom_palette_input(
    colors: list[str],
    shares: list[float],
) -> tuple[bool, list[str], list[str]]:
    """Validate 5 HEX colors and 5 shares before calling POST /v1/predictions."""
    errors: list[str] = []
    normalized_colors: list[str] = []

    if len(colors) != 5:
        errors.append("Se requieren exactamente 5 colores HEX.")
    else:
        for idx, raw in enumerate(colors):
            cleaned = str(raw).strip().upper()
            if not HEX_RE.fullmatch(cleaned):
                errors.append(f"Color {idx + 1} ('{raw}') debe cumplir el formato #RRGGBB.")
            normalized_colors.append(cleaned)

    if len(shares) != 5:
        errors.append("Se requieren exactamente 5 proporciones.")
    else:
        parsed_shares: list[float] = []
        for idx, val in enumerate(shares):
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                errors.append(f"Proporción {idx + 1} debe ser numérica.")
                continue
            num = float(val)
            if not math.isfinite(num) or num < 0.0 or num > 1.0:
                errors.append(f"Proporción {idx + 1} debe estar entre 0.0 y 1.0.")
            else:
                parsed_shares.append(num)

        if len(parsed_shares) == 5:
            total = sum(parsed_shares)
            if total <= 0.0:
                errors.append("La suma de proporciones debe ser mayor que 0.")
            elif abs(total - 1.0) > 0.05:
                errors.append(
                    f"La suma de proporciones es {total:.4f}; debe estar en [0.95, 1.05]."
                )

    return len(errors) == 0, errors, normalized_colors


def build_asset_filename(
    artwork_id: int,
    variant: str,
    suffix: str,
    mode: str = "strict",
) -> str:
    """Build differentiated download filename for strict vs flexible mode."""
    mode_tag = "_flexible" if mode == "flexible" else ""
    return f"paletteforge_{int(artwork_id)}_{variant.lower()}{mode_tag}_{suffix}"


def filter_artworks_catalog(
    items: list[dict[str, Any]],
    *,
    department: str | None = None,
    accessibility: str | None = None,
    search_query: str = "",
) -> list[dict[str, Any]]:
    """Filter full artwork catalog by department, WCAG accessibility, and search query."""
    dept_needle = department.strip().lower() if department else ""
    acc_mode = accessibility.strip().lower() if accessibility else "all"
    needle = search_query.strip().lower()

    results: list[dict[str, Any]] = []
    for item in items:
        if dept_needle and (item.get("department") or "").strip().lower() != dept_needle:
            continue
        is_acc = bool(item.get("wcag_accessible"))
        if acc_mode in ("compatible", "strict") and not is_acc:
            continue
        if acc_mode in ("flexible", "incompatible") and is_acc:
            continue
        if needle and not (
            needle in str(item.get("id", "")).lower()
            or needle in str(item.get("title") or "").lower()
            or needle in str(item.get("artist") or "").lower()
            or needle in str(item.get("accession_number") or "").lower()
        ):
            continue
        results.append(item)
    return results
