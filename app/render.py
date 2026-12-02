"""Shared Pillow graphic engine for Palette Forge Studio (Poster, Title, HUD)."""

from __future__ import annotations

import io
import math
import os
from dataclasses import dataclass, replace
from typing import Any, Literal, Sequence

from PIL import Image, ImageDraw, ImageFont

from app.art_directions import ArtDirectionKey, StyleVariant
from app.contrast import MIN_TEXT_CONTRAST, contrast_ratio, evaluate_palette_contrast
from app.guidance import RenderGuide

ScreenKind = Literal["title", "hud"]
GenerationMode = Literal["strict", "flexible"]

AUX_BLACK: tuple[int, int, int] = (0, 0, 0)
AUX_WHITE: tuple[int, int, int] = (255, 255, 255)

POSTER_SIZE = (1240, 1754)
SCREEN_SIZE = (1920, 1080)
SAFE_MARGIN = 64

# Editorial neutrals allowed exclusively on posters (never in strict title/HUD)
POSTER_BG = (18, 20, 23)
POSTER_CARD = (27, 30, 35)
POSTER_BORDER = (53, 59, 67)
POSTER_TEXT = (241, 238, 232)
POSTER_MUTED = (177, 182, 191)


class PaletteContrastError(ValueError):
    """Raised when a palette has no color pair meeting WCAG >= 4.5:1."""

    def __init__(self, message: str, max_ratio: float, best_pair: dict | None = None):
        super().__init__(message)
        self.max_ratio = max_ratio
        self.best_pair = best_pair


@dataclass(frozen=True)
class FunctionalRoles:
    """Resolved strict-palette functional colors and verified contrast ratios."""

    surface: tuple[int, int, int]
    surface_alt: tuple[int, int, int]
    primary: tuple[int, int, int]
    ornament: tuple[int, int, int]
    ornament_alt: tuple[int, int, int]
    text_on_surface: tuple[int, int, int]
    text_muted_on_surface: tuple[int, int, int]
    text_on_surface_alt: tuple[int, int, int]
    text_on_primary: tuple[int, int, int]
    hex_map: dict[tuple[int, int, int], str]
    generation_mode: GenerationMode = "strict"
    auxiliary_colors: tuple[str, ...] = ()
    text_only_auxiliaries: bool = False

    def to_hex(self, rgb: tuple[int, int, int]) -> str:
        """Return uppercase HEX for a palette RGB tuple."""
        return self.hex_map.get(rgb, f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}")

    def graphic(self, color: tuple[int, int, int], background: tuple[int, int, int]) -> tuple[int, int, int]:
        if not self.text_only_auxiliaries or self.to_hex(color) not in self.auxiliary_colors:
            return color
        return max((self.ornament, self.ornament_alt, self.primary, self.surface, self.surface_alt),
                   key=lambda item: contrast_ratio(item, background))


@dataclass(frozen=True)
class ContrastEntry:
    """Contrast verification record for one rendered textual element."""

    element: str
    bg_hex: str
    fg_hex: str
    ratio: float
    passes_aa: bool


def _rgb_tuple(rgb_seq: Sequence[int]) -> tuple[int, int, int]:
    return (int(rgb_seq[0]), int(rgb_seq[1]), int(rgb_seq[2]))


def resolve_functional_roles(
    palette: Sequence[dict[str, Any]],
    roles: dict[str, str] | None = None,
    min_ratio: float = MIN_TEXT_CONTRAST,
    mode: GenerationMode = "strict",
) -> FunctionalRoles:
    """Select functional UI roles from a 5-color palette with WCAG >= 4.5:1.

    In ``strict`` mode, only the 5 original palette colors are allowed and
    ``PaletteContrastError`` is raised if no pair reaches ``min_ratio``.
    In ``flexible`` mode, if the 5 colors alone cannot reach ``min_ratio``,
    pure black (``#000000``) and/or white (``#FFFFFF``) are used exclusively
    for text roles that need legibility while preserving the 5 original colors
    for surfaces and ornaments.
    """
    eval_res = evaluate_palette_contrast(palette, min_ratio=min_ratio)
    if not eval_res["accessible"] and mode == "strict":
        raise PaletteContrastError(
            f"No palette color pair reaches WCAG {min_ratio:.1f}:1 "
            f"(max observed: {eval_res['max_ratio']:.2f}:1).",
            max_ratio=float(eval_res["max_ratio"]),
            best_pair=eval_res["best_pair"],
        )

    rgbs = [_rgb_tuple(item["rgb"]) for item in palette]
    hex_map = {_rgb_tuple(item["rgb"]): str(item["hex"]).upper() for item in palette}
    hex_to_rgb = {str(item["hex"]).upper(): _rgb_tuple(item["rgb"]) for item in palette}

    def _valid_partners(bg: tuple[int, int, int]) -> list[tuple[tuple[int, int, int], float]]:
        partners = [
            (fg, contrast_ratio(bg, fg))
            for fg in rgbs
            if fg != bg and contrast_ratio(bg, fg) >= min_ratio
        ]
        partners.sort(key=lambda item: -item[1])
        return partners

    # Prefer semantic dark role as surface if it supports >= 4.5:1 text
    dark_rgb = hex_to_rgb.get((roles or {}).get("dark", "").upper())
    candidates = [c for c in rgbs if _valid_partners(c)]
    if not candidates and mode == "flexible":
        return _resolve_flexible_roles(rgbs, hex_map, hex_to_rgb, roles, min_ratio)
    if dark_rgb and dark_rgb in candidates:
        surface = dark_rgb
    else:
        surface = max(
            candidates,
            key=lambda c: (len(_valid_partners(c)), _valid_partners(c)[0][1]),
        )

    surface_partners = _valid_partners(surface)
    text_on_surface = surface_partners[0][0]
    text_muted_on_surface = (
        surface_partners[1][0] if len(surface_partners) > 1 else text_on_surface
    )

    # Secondary panel surface: distinct color that still supports >= 4.5:1 text
    alt_candidates = [c for c in candidates if c != surface]
    if alt_candidates:
        # Prefer a partner with lower contrast diff from surface (subtle step) that still has >=4.5 text
        surface_alt = min(
            alt_candidates,
            key=lambda c: (contrast_ratio(surface, c), -_valid_partners(c)[0][1]),
        )
    else:
        surface_alt = surface
    text_on_surface_alt = _valid_partners(surface_alt)[0][0]

    # Primary (focused button / highlight fill): prefer high-contrast partner of surface
    primary_candidates = [c for c in candidates if c not in (surface, surface_alt)]
    if primary_candidates:
        primary = max(primary_candidates, key=lambda c: contrast_ratio(surface, c))
    else:
        primary = text_on_surface
    text_on_primary = _valid_partners(primary)[0][0]

    # Remaining colors for non-text ornaments, dividers, and tracks
    accent_rgb = hex_to_rgb.get((roles or {}).get("accent", "").upper())
    used = {surface, surface_alt, primary}
    remaining = [c for c in rgbs if c not in used]
    if accent_rgb and accent_rgb not in used:
        ornament = accent_rgb
    elif remaining:
        ornament = remaining[0]
    else:
        ornament = text_muted_on_surface

    remaining_alt = [c for c in remaining if c != ornament]
    ornament_alt = remaining_alt[0] if remaining_alt else (
        surface_alt if surface_alt != surface else text_muted_on_surface
    )

    return FunctionalRoles(
        surface=surface,
        surface_alt=surface_alt,
        primary=primary,
        ornament=ornament,
        ornament_alt=ornament_alt,
        text_on_surface=text_on_surface,
        text_muted_on_surface=text_muted_on_surface,
        text_on_surface_alt=text_on_surface_alt,
        text_on_primary=text_on_primary,
        hex_map=hex_map,
        generation_mode=mode,
        auxiliary_colors=(),
    )


def _resolve_flexible_roles(
    rgbs: list[tuple[int, int, int]],
    hex_map: dict[tuple[int, int, int], str],
    hex_to_rgb: dict[str, tuple[int, int, int]],
    roles: dict[str, str] | None,
    min_ratio: float,
) -> FunctionalRoles:
    """Preserve original palette for surfaces/ornaments and fall back to #000000/#FFFFFF for text."""
    dark_rgb = hex_to_rgb.get((roles or {}).get("dark", "").upper())
    accent_rgb = hex_to_rgb.get((roles or {}).get("accent", "").upper())

    surface = dark_rgb if dark_rgb else rgbs[0]
    other_rgbs = [c for c in rgbs if c != surface]
    surface_alt = (
        min(other_rgbs, key=lambda c: contrast_ratio(surface, c))
        if other_rgbs
        else surface
    )
    primary_pool = [c for c in rgbs if c not in (surface, surface_alt)]
    if accent_rgb and accent_rgb in primary_pool:
        primary = accent_rgb
    elif primary_pool:
        primary = max(primary_pool, key=lambda c: contrast_ratio(surface, c))
    else:
        primary = surface_alt

    used = {surface, surface_alt, primary}
    remaining = [c for c in rgbs if c not in used]
    ornament = accent_rgb if (accent_rgb and accent_rgb not in used) else (remaining[0] if remaining else primary)
    remaining_alt = [c for c in remaining if c != ornament]
    ornament_alt = remaining_alt[0] if remaining_alt else surface_alt

    used_aux: list[str] = []
    full_hex_map = dict(hex_map)

    def _pick_text(bg: tuple[int, int, int]) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
        valid_orig = sorted(
            [(c, contrast_ratio(bg, c)) for c in rgbs if c != bg and contrast_ratio(bg, c) >= min_ratio],
            key=lambda item: -item[1],
        )
        if valid_orig:
            primary_txt = valid_orig[0][0]
            muted_txt = valid_orig[1][0] if len(valid_orig) > 1 else primary_txt
            return primary_txt, muted_txt
        aux = max((AUX_WHITE, AUX_BLACK), key=lambda cand: contrast_ratio(bg, cand))
        aux_hex = f"#{aux[0]:02X}{aux[1]:02X}{aux[2]:02X}"
        full_hex_map[aux] = aux_hex
        if aux_hex not in used_aux:
            used_aux.append(aux_hex)
        return aux, aux

    text_on_surface, text_muted_on_surface = _pick_text(surface)
    text_on_surface_alt, _ = _pick_text(surface_alt)
    text_on_primary, _ = _pick_text(primary)

    return FunctionalRoles(
        surface=surface,
        surface_alt=surface_alt,
        primary=primary,
        ornament=ornament,
        ornament_alt=ornament_alt,
        text_on_surface=text_on_surface,
        text_muted_on_surface=text_muted_on_surface,
        text_on_surface_alt=text_on_surface_alt,
        text_on_primary=text_on_primary,
        hex_map=full_hex_map,
        generation_mode="flexible",
        auxiliary_colors=tuple(used_aux),
    )


def get_font(
    size: int,
    role: Literal["sans", "serif", "mono"] = "sans",
    bold: bool = False,
    family: str | None = None,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a local resources/fonts font or OS fallback, never downloading at runtime."""
    from pathlib import Path

    local_family_map: dict[tuple[str, bool], list[str]] = {
        ("cinzel", True): ["Cinzel-Bold.ttf", "Cinzel-SemiBold.ttf", "Cinzel[wght].ttf", "Cinzel.ttf"],
        ("cinzel", False): ["Cinzel-Regular.ttf", "Cinzel-Medium.ttf", "Cinzel[wght].ttf", "Cinzel.ttf"],
        ("cormorant", True): ["CormorantGaramond-Bold.ttf", "CormorantGaramond-SemiBold.ttf", "CormorantGaramond.ttf"],
        ("cormorant", False): ["CormorantGaramond-Regular.ttf", "CormorantGaramond-Medium.ttf", "CormorantGaramond.ttf"],
        ("cormorant_editorial", True): ["CormorantGaramond[wght].ttf"],
        ("cormorant_editorial", False): ["CormorantGaramond[wght].ttf"],
        ("cormorant_italic", True): ["CormorantGaramond-Italic[wght].ttf"],
        ("cormorant_italic", False): ["CormorantGaramond-Italic[wght].ttf"],
        ("space_grotesk", True): ["SpaceGrotesk-Bold.ttf", "SpaceGrotesk-SemiBold.ttf", "SpaceGrotesk[wght].ttf"],
        ("space_grotesk", False): ["SpaceGrotesk-Regular.ttf", "SpaceGrotesk-Medium.ttf", "SpaceGrotesk[wght].ttf"],
        ("ibm_plex_mono", True): ["IBMPlexMono-Bold.ttf", "IBMPlexMono-SemiBold.ttf", "IBMPlexMono.ttf"],
        ("ibm_plex_mono", False): ["IBMPlexMono-Regular.ttf", "IBMPlexMono-Medium.ttf", "IBMPlexMono.ttf"],
    }
    fonts_root = Path(__file__).resolve().parent.parent / "resources" / "fonts"
    if family and fonts_root.exists():
        for fname in local_family_map.get((family.lower(), bold), []):
            matches = list(fonts_root.rglob(fname))
            for match in matches:
                try:
                    return ImageFont.truetype(str(match), size=size)
                except OSError:
                    continue

    candidates_map = {
        ("serif", True): ["georgiab.ttf", "DejaVuSerif-Bold.ttf", "timesbd.ttf", "arialbd.ttf"],
        ("serif", False): ["georgia.ttf", "DejaVuSerif.ttf", "times.ttf", "arial.ttf"],
        ("sans", True): ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"],
        ("sans", False): ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"],
        ("mono", True): ["consolab.ttf", "DejaVuSansMono-Bold.ttf", "courbd.ttf"],
        ("mono", False): ["consola.ttf", "DejaVuSansMono.ttf", "cour.ttf"],
    }
    search_dirs = ["", "C:/Windows/Fonts/", "/usr/share/fonts/truetype/"]
    for font_name in candidates_map[(role, bold)]:
        for prefix in search_dirs:
            path = f"{prefix}{font_name}" if prefix else font_name
            if prefix and not os.path.exists(path):
                continue
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def _variant_fonts(variant: StyleVariant) -> dict[str, tuple[Literal["sans", "serif", "mono"], str]]:
    """Return display, body, and mono font role+family pairs per style variant."""
    if variant == "NOCTURNE":
        return {"display": ("serif", "cinzel"), "body": ("serif", "cinzel"), "mono": ("mono", "ibm_plex_mono")}
    if variant == "ATLAS":
        return {"display": ("serif", "cormorant"), "body": ("sans", "cormorant"), "mono": ("mono", "ibm_plex_mono")}
    return {"display": ("sans", "space_grotesk"), "body": ("sans", "space_grotesk"), "mono": ("mono", "ibm_plex_mono")}


def measure_text(
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> tuple[int, int]:
    """Measure rendered width and height using textbbox."""
    dummy = Image.new("L", (1, 1), 0)
    draw = ImageDraw.Draw(dummy)
    bbox = draw.textbbox((0, 0), text, font=font)
    return int(bbox[2] - bbox[0]), int(bbox[3] - bbox[1])


def wrap_text(
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
    max_lines: int = 2,
) -> list[str]:
    """Wrap text into lines fitting within max_width without clipping."""
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        w, _ = measure_text(candidate, font)
        if w <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
            if len(lines) == max_lines - 1:
                break
    remaining_words_idx = sum(len(line.split()) for line in lines)
    if len(lines) < max_lines:
        tail = " ".join(words[remaining_words_idx:]) if lines else current
        if not lines:
            tail = current
        lines.append(tail)

    # Ellipsize final line only if it still exceeds max_width
    last = lines[-1]
    w, _ = measure_text(last, font)
    if w > max_width:
        while len(last) > 3 and measure_text(last + "...", font)[0] > max_width:
            last = last[:-1].rstrip()
        lines[-1] = last + "..."
    return lines


def fit_font_size(
    text: str,
    role: Literal["sans", "serif", "mono"],
    bold: bool,
    start_size: int,
    min_size: int,
    max_width: int,
    family: str | None = None,
) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, int]:
    """Shrink font size until single-line text fits max_width or min_size is reached."""
    for size in range(start_size, min_size - 1, -2):
        font = get_font(size=size, role=role, bold=bold, family=family)
        w, _ = measure_text(text, font)
        if w <= max_width:
            return font, size
    return get_font(size=min_size, role=role, bold=bold, family=family), min_size


def fit_guided_font(
    value: str, role: Literal["sans", "serif", "mono"], family: str, width: int,
    start: int, minimum: int, *, bold: bool = False,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font, _ = fit_font_size(value, role, bold, start, minimum, width, family)
    if measure_text(value, font)[0] > width:
        raise ValueError("El texto excede el espacio disponible para esta dirección artística")
    return font


def draw_text_binary(
    canvas: Image.Image,
    pos: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fg_rgb: tuple[int, int, int],
    bg_rgb: tuple[int, int, int],
    element: str,
    audit: list[ContrastEntry],
    anchor: str = "lt",
) -> tuple[int, int, int, int]:
    """Draw text onto an RGB canvas using a binary threshold mask (zero new colors)."""
    ratio = round(contrast_ratio(bg_rgb, fg_rgb), 4)
    audit.append(
        ContrastEntry(
            element=element,
            bg_hex=f"#{bg_rgb[0]:02X}{bg_rgb[1]:02X}{bg_rgb[2]:02X}",
            fg_hex=f"#{fg_rgb[0]:02X}{fg_rgb[1]:02X}{fg_rgb[2]:02X}",
            ratio=ratio,
            passes_aa=ratio >= MIN_TEXT_CONTRAST,
        )
    )
    if ratio < MIN_TEXT_CONTRAST:
        raise PaletteContrastError(
            f"Text element '{element}' contrast {ratio:.2f}:1 < {MIN_TEXT_CONTRAST}:1",
            max_ratio=ratio,
        )

    probe = ImageDraw.Draw(canvas)
    bbox = probe.textbbox(pos, text, font=font, anchor=anchor)
    pad = 4
    w = max(1, int(bbox[2] - bbox[0]) + pad * 2)
    h = max(1, int(bbox[3] - bbox[1]) + pad * 2)
    mask_l = Image.new("L", (w, h), 0)
    mask_draw = ImageDraw.Draw(mask_l)
    local_x = pos[0] - bbox[0] + pad
    local_y = pos[1] - bbox[1] + pad
    mask_draw.text((local_x, local_y), text, font=font, fill=255, anchor=anchor)
    binary_mask = mask_l.point(lambda px: 255 if px >= 115 else 0, mode="1")
    canvas.paste(fg_rgb, (int(bbox[0]) - pad, int(bbox[1]) - pad), binary_mask)
    return (int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3]))


def draw_panel(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: tuple[int, int, int],
    border: tuple[int, int, int],
    accent_bar: tuple[int, int, int] | None = None,
    border_width: int = 2,
    corner_ticks: bool = True,
) -> None:
    """Draw a structured UI panel with hairline border and optional corner brackets."""
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=fill, outline=border, width=border_width)
    if accent_bar is not None:
        draw.rectangle((x0, y0, x0 + 6, y1), fill=accent_bar)
    if corner_ticks:
        tick = 12
        for cx, cy, dx, dy in (
            (x0, y0, 1, 1),
            (x1, y0, -1, 1),
            (x0, y1, 1, -1),
            (x1, y1, -1, -1),
        ):
            draw.line((cx, cy, cx + dx * tick, cy), fill=accent_bar or border, width=3)
            draw.line((cx, cy, cx, cy + dy * tick), fill=accent_bar or border, width=3)


def draw_button(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    label: str,
    focused: bool,
    roles: FunctionalRoles,
    variant: StyleVariant,
    audit: list[ContrastEntry],
    element: str,
    index_tag: str | None = None,
) -> None:
    """Draw a variant-styled game menu button with visible focus state and verified contrast."""
    x0, y0, x1, y1 = box
    mid_y = (y0 + y1) // 2
    bg = roles.primary if focused else roles.surface_alt
    fg = roles.text_on_primary if focused else roles.text_on_surface_alt
    border = roles.graphic(roles.text_on_surface, bg) if focused else roles.ornament
    graphic_fg = roles.graphic(fg, bg)
    vfonts = _variant_fonts(variant)

    if variant == "NOCTURNE":
        # Medieval ceremonial pointed-arch / chamfered banner button, centered typography
        tip = 18
        pts = [
            (x0 + tip, y0),
            (x1 - tip, y0),
            (x1, mid_y),
            (x1 - tip, y1),
            (x0 + tip, y1),
            (x0, mid_y),
        ]
        draw.polygon(pts, fill=bg, outline=border, width=3 if focused else 2)
        inset = 6
        inner_pts = [
            (x0 + tip + 2, y0 + inset),
            (x1 - tip - 2, y0 + inset),
            (x1 - inset - 2, mid_y),
            (x1 - tip - 2, y1 - inset),
            (x0 + tip + 2, y1 - inset),
            (x0 + inset + 2, mid_y),
        ]
        draw.polygon(inner_pts, outline=graphic_fg if focused else roles.ornament_alt, width=1)
        if focused:
            # Symmetrical diamond sigils flanking the centered label
            for sx in (x0 + 34, x1 - 34):
                draw.polygon([(sx, mid_y - 7), (sx + 7, mid_y), (sx, mid_y + 7), (sx - 7, mid_y)], fill=graphic_fg)
        disp_role, disp_fam = vfonts["display"]
        font, _ = fit_font_size(label, disp_role, bold=focused, start_size=24, min_size=16, max_width=(x1 - x0 - 110), family=disp_fam)
        draw_text_binary(
            canvas,
            ((x0 + x1) // 2, mid_y),
            label,
            font=font,
            fg_rgb=fg,
            bg_rgb=bg,
            element=element,
            audit=audit,
            anchor="mm",
        )
        return

    if variant == "ORBIT":
        # Sci-fi cut-corner chamfered plate with numeric index tag
        cut = 16
        pts = [
            (x0, y0),
            (x1 - cut, y0),
            (x1, y0 + cut),
            (x1, y1),
            (x0 + cut, y1),
            (x0, y1 - cut),
        ]
        draw.polygon(pts, fill=bg, outline=border, width=3 if focused else 2)
        if focused:
            draw.rectangle((x0 + 6, y0 + 6, x0 + 14, y1 - cut), fill=graphic_fg)
            draw.polygon([(x1 - 24, y0 + 14), (x1 - 12, y0 + 14), (x1 - 12, y0 + 26)], fill=graphic_fg)
        text_x = x0 + 30
        if index_tag:
            mono_role, mono_fam = vfonts["mono"]
            idx_font = get_font(16, role=mono_role, bold=True, family=mono_fam)
            draw_text_binary(
                canvas,
                (text_x, mid_y),
                index_tag,
                font=idx_font,
                fg_rgb=fg,
                bg_rgb=bg,
                element=f"{element}_idx",
                audit=audit,
                anchor="lm",
            )
            text_x += 44
        disp_role, disp_fam = vfonts["display"]
        font, _ = fit_font_size(label, disp_role, bold=focused, start_size=23, min_size=16, max_width=(x1 - text_x - 36), family=disp_fam)
        draw_text_binary(
            canvas,
            (text_x, mid_y),
            label,
            font=font,
            fg_rgb=fg,
            bg_rgb=bg,
            element=element,
            audit=audit,
            anchor="lm",
        )
        return

    # ATLAS: Asymmetric cartographic survey bar with waypoint diamond
    draw.rectangle(box, fill=bg, outline=border, width=3 if focused else 2)
    draw.rectangle((x0, y0, x0 + 6, y1), fill=graphic_fg if focused else roles.ornament)
    if focused:
        draw.polygon([(x0 + 22, mid_y - 6), (x0 + 28, mid_y), (x0 + 22, mid_y + 6), (x0 + 16, mid_y)], fill=graphic_fg)
        draw.polygon([(x1 - 24, mid_y - 6), (x1 - 12, mid_y), (x1 - 24, mid_y + 6)], fill=graphic_fg)
    disp_role, disp_fam = vfonts["display"]
    font, _ = fit_font_size(label, disp_role, bold=focused, start_size=24, min_size=16, max_width=(x1 - x0 - 80), family=disp_fam)
    draw_text_binary(
        canvas,
        (x0 + 40, mid_y),
        label,
        font=font,
        fg_rgb=fg,
        bg_rgb=bg,
        element=element,
        audit=audit,
        anchor="lm",
    )


def draw_stat_bar(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    ratio_value: float,
    label: str,
    value_text: str,
    roles: FunctionalRoles,
    fill_color: tuple[int, int, int],
    audit: list[ContrastEntry],
    element: str,
) -> None:
    """Draw a segmented resource bar with guaranteed legible header above it."""
    x0, y0, x1, y1 = box
    lbl_font = get_font(16, role="mono", bold=True)
    draw_text_binary(
        canvas,
        (x0, y0),
        label,
        font=lbl_font,
        fg_rgb=roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element=f"{element}_label",
        audit=audit,
        anchor="lt",
    )
    draw_text_binary(
        canvas,
        (x1, y0),
        value_text,
        font=lbl_font,
        fg_rgb=roles.text_muted_on_surface if contrast_ratio(roles.surface_alt, roles.text_muted_on_surface) >= MIN_TEXT_CONTRAST else roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element=f"{element}_value",
        audit=audit,
        anchor="rt",
    )
    bar_top = y0 + 24
    bar_box = (x0, bar_top, x1, y1)
    draw.rectangle(bar_box, fill=roles.surface, outline=roles.ornament, width=2)
    inner_w = max(1, (x1 - x0 - 6))
    fill_w = max(2, int(inner_w * max(0.0, min(1.0, ratio_value))))
    draw.rectangle((x0 + 3, bar_top + 3, x0 + 3 + fill_w, y1 - 3), fill=fill_color)
    # Subtle segment dividers in surface color
    segments = 10
    for s in range(1, segments):
        sx = x0 + 3 + int(inner_w * s / segments)
        draw.line((sx, bar_top + 3, sx, y1 - 3), fill=roles.surface, width=2)


def draw_procedural_icon(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    radius: int,
    icon_index: int,
    variant: StyleVariant,
    color: tuple[int, int, int],
    bg_color: tuple[int, int, int],
) -> None:
    """Draw original vector geometric icons for HUD slots without external assets."""
    r = radius
    if variant == "NOCTURNE":
        if icon_index == 0:  # Blade / Dagger
            draw.polygon([(cx, cy - r), (cx + 6, cy + 4), (cx, cy + 8), (cx - 6, cy + 4)], fill=color)
            draw.line((cx - 12, cy + 6, cx + 12, cy + 6), fill=color, width=3)
            draw.line((cx, cy + 6, cx, cy + r), fill=color, width=3)
        elif icon_index == 1:  # Sigil Diamond
            draw.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], outline=color, width=3)
            draw.polygon([(cx, cy - r // 2), (cx + r // 2, cy), (cx, cy + r // 2), (cx - r // 2, cy)], fill=color)
        elif icon_index == 2:  # Shield Crest
            draw.polygon(
                [(cx - r + 4, cy - r + 4), (cx + r - 4, cy - r + 4), (cx + r - 4, cy), (cx, cy + r), (cx - r + 4, cy)],
                outline=color,
                width=3,
            )
            draw.line((cx, cy - r + 8, cx, cy + r - 6), fill=color, width=2)
        else:  # Lantern / Chalice
            draw.rectangle((cx - 8, cy - r + 6, cx + 8, cy + 6), outline=color, width=3)
            draw.polygon([(cx - 10, cy - r + 6), (cx + 10, cy - r + 6), (cx, cy - r - 2)], fill=color)
            draw.line((cx - 10, cy + 12, cx + 10, cy + 12), fill=color, width=3)
    elif variant == "ATLAS":
        if icon_index == 0:  # Compass Needle
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=2)
            draw.polygon([(cx, cy - r + 3), (cx + 6, cy), (cx, cy + r - 3), (cx - 6, cy)], fill=color)
            draw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=bg_color)
        elif icon_index == 1:  # Mountain Peaks
            draw.polygon([(cx - r, cy + r - 4), (cx - 4, cy - r + 4), (cx + 10, cy + r - 4)], outline=color, width=3)
            draw.polygon([(cx - 4, cy + r - 4), (cx + 8, cy - r + 10), (cx + r, cy + r - 4)], fill=color)
        elif icon_index == 2:  # Rolled Map
            draw.rectangle((cx - r + 4, cy - r + 6, cx + r - 4, cy + r - 6), outline=color, width=3)
            draw.line((cx - 8, cy - 4, cx + 8, cy + 4), fill=color, width=2)
            draw.line((cx - 8, cy + 6, cx + 6, cy - 4), fill=color, width=2)
        else:  # Waypoint Beacon
            draw.line((cx, cy - r, cx, cy + r), fill=color, width=3)
            draw.polygon([(cx, cy - r), (cx + r - 2, cy - r + 9), (cx, cy - r + 18)], fill=color)
            draw.line((cx - 10, cy + r, cx + 10, cy + r), fill=color, width=3)
    else:  # ORBIT
        if icon_index == 0:  # Orbital Ring
            draw.ellipse((cx - r, cy - r // 2, cx + r, cy + r // 2), outline=color, width=2)
            draw.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=color)
            draw.ellipse((cx + r - 6, cy - 3, cx + r, cy + 3), fill=color)
        elif icon_index == 1:  # Target Reticle
            draw.ellipse((cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2), outline=color, width=2)
            draw.line((cx - r - 2, cy, cx - 5, cy), fill=color, width=2)
            draw.line((cx + 5, cy, cx + r + 2, cy), fill=color, width=2)
            draw.line((cx, cy - r - 2, cx, cy - 5), fill=color, width=2)
            draw.line((cx, cy + 5, cx, cy + r + 2), fill=color, width=2)
        elif icon_index == 2:  # Energy Core Hex
            pts = [
                (cx + int(r * math.cos(math.radians(60 * a))), cy + int(r * math.sin(math.radians(60 * a))))
                for a in range(6)
            ]
            draw.polygon(pts, outline=color, width=3)
            draw.rectangle((cx - 5, cy - 5, cx + 5, cy + 5), fill=color)
        else:  # Thruster / Telemetry Bars
            for idx_b, h_b in enumerate((10, 18, 26)):
                bx = cx - 12 + idx_b * 10
                draw.rectangle((bx, cy + r - 4 - h_b, bx + 6, cy + r - 4), fill=color)


def _draw_pointed_arch(
    draw: ImageDraw.ImageDraw,
    cx: int,
    base_y: int,
    half_w: int,
    height: int,
    outline: tuple[int, int, int],
    fill: tuple[int, int, int] | None = None,
    width: int = 2,
) -> None:
    """Draw a Gothic pointed lancet arch using polyline/polygon approximation."""
    spring_y = base_y - int(height * 0.62)
    apex_y = base_y - height
    pts: list[tuple[int, int]] = [(cx - half_w, base_y), (cx - half_w, spring_y)]
    steps = 10
    for i in range(1, steps + 1):
        t = i / steps
        x = int(round((cx - half_w) + half_w * (t ** 0.78)))
        y = int(round(spring_y - (spring_y - apex_y) * math.sin(t * math.pi / 2)))
        pts.append((x, y))
    for i in range(steps - 1, -1, -1):
        t = i / steps
        x = int(round((cx + half_w) - half_w * (t ** 0.78)))
        y = int(round(spring_y - (spring_y - apex_y) * math.sin(t * math.pi / 2)))
        pts.append((x, y))
    pts.append((cx + half_w, base_y))
    if fill is not None:
        draw.polygon(pts, fill=fill, outline=outline, width=width)
    else:
        draw.polygon(pts, outline=outline, width=width)


def _draw_compass_rose(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    outer_r: int,
    c_main: tuple[int, int, int],
    c_alt: tuple[int, int, int],
    c_fill: tuple[int, int, int],
) -> None:
    """Draw a multi-layered cartographic compass rose with cardinal star points."""
    for r, col in ((outer_r, c_alt), (int(outer_r * 0.82), c_main), (int(outer_r * 0.42), c_alt)):
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=2)
    for deg in range(0, 360, 15):
        rad = math.radians(deg)
        r_in = outer_r - (16 if deg % 45 == 0 else 8)
        draw.line(
            (cx + int(r_in * math.cos(rad)), cy + int(r_in * math.sin(rad)),
             cx + int(outer_r * math.cos(rad)), cy + int(outer_r * math.sin(rad))),
            fill=c_main if deg % 45 == 0 else c_alt,
            width=2,
        )
    # 8-point star
    for deg in range(0, 360, 45):
        rad = math.radians(deg)
        tip_r = int(outer_r * (0.78 if deg % 90 == 0 else 0.52))
        side_r = int(outer_r * 0.14)
        tx = cx + int(tip_r * math.cos(rad))
        ty = cy + int(tip_r * math.sin(rad))
        lx = cx + int(side_r * math.cos(rad + math.pi / 2))
        ly = cy + int(side_r * math.sin(rad + math.pi / 2))
        rx = cx + int(side_r * math.cos(rad - math.pi / 2))
        ry = cy + int(side_r * math.sin(rad - math.pi / 2))
        draw.polygon([(cx, cy), (tx, ty), (lx, ly)], fill=c_main)
        draw.polygon([(cx, cy), (tx, ty), (rx, ry)], fill=c_fill, outline=c_main, width=1)
    draw.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=c_fill, outline=c_main, width=2)


def draw_background_ornament(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    variant: StyleVariant,
    roles: FunctionalRoles,
    mode: ScreenKind,
) -> None:
    """Draw variant-specific procedural illustrations using exclusively strict palette colors."""
    c1 = roles.ornament
    c2 = roles.ornament_alt
    c3 = roles.surface_alt if roles.surface_alt != roles.surface else roles.ornament

    if variant == "NOCTURNE":
        if mode == "title":
            # Ceremonial symmetrical Gothic cathedral nave & rose window
            cx = width // 2
            # Side buttress silhouettes
            for sx0, sx1 in ((SAFE_MARGIN, 340), (width - 340, width - SAFE_MARGIN)):
                draw.rectangle((sx0, SAFE_MARGIN, sx1, height - SAFE_MARGIN), fill=c3, outline=c2, width=1)
            # Symmetrical twin pointed lancet windows flanking center
            for arch_x in (202, 410, width - 410, width - 202):
                _draw_pointed_arch(draw, arch_x, height - SAFE_MARGIN, 74, 720, outline=c1, fill=roles.surface, width=2)
                _draw_pointed_arch(draw, arch_x, height - SAFE_MARGIN - 20, 48, 590, outline=c2, width=1)
                draw.line((arch_x, 300, arch_x, height - SAFE_MARGIN), fill=c2, width=1)
            # Central rose-window tracery behind upper ceremonial emblem
            rose_y = 260
            for rad, col in ((340, c2), (275, c1), (200, c2), (125, c1)):
                pts = [
                    (cx + int(rad * math.cos(math.radians(22.5 * k))), rose_y + int(rad * math.sin(math.radians(22.5 * k))))
                    for k in range(16)
                ]
                draw.polygon(pts, outline=col, width=2)
            for deg in range(0, 360, 30):
                rad_a = math.radians(deg)
                draw.line(
                    (cx + int(70 * math.cos(rad_a)), rose_y + int(70 * math.sin(rad_a)),
                     cx + int(340 * math.cos(rad_a)), rose_y + int(340 * math.sin(rad_a))),
                    fill=c2,
                    width=1,
                )
            # Ceremonial vertical axis spires
            draw.line((cx, SAFE_MARGIN, cx, height - SAFE_MARGIN), fill=c2, width=1)
        else:
            # Atmospheric cathedral nave & vaulted arches behind HUD without cluttering center
            cx = width // 2
            # Subtle vaulted ceiling ribs & distant nave colonnade
            for arch_x in (290, 560, width - 560, width - 290):
                _draw_pointed_arch(draw, arch_x, height - 110, 96, 620, outline=c3, width=2)
                _draw_pointed_arch(draw, arch_x, height - 110, 62, 500, outline=c2, width=1)
            # Distant altar arch in background
            _draw_pointed_arch(draw, cx, height - 180, 190, 560, outline=c3, width=2)
            _draw_pointed_arch(draw, cx, height - 180, 130, 440, outline=c2, width=1)
            # Floor perspective flagstones
            horizon_y = height - 180
            draw.line((SAFE_MARGIN, horizon_y, width - SAFE_MARGIN, horizon_y), fill=c3, width=1)
            for fx in range(-600, width + 601, 220):
                draw.line((cx + (fx - cx) // 4, horizon_y, fx, height - SAFE_MARGIN), fill=c3, width=1)
            # Subtle gothic crosshair
            cy = height // 2
            draw.polygon([(cx, cy - 18), (cx + 10, cy), (cx, cy + 18), (cx - 10, cy)], outline=c1, width=1)

    elif variant == "ATLAS":
        if mode == "title":
            # Procedural layered alpine mountain ranges + topographic contours + compass rose + expedition trail
            # Distant topographic contour arcs in upper sky
            for rx, ry in ((760, 420), (620, 340), (480, 260)):
                draw.ellipse((1360 - rx, 420 - ry, 1360 + rx, 420 + ry), outline=c3, width=1)
            # Far mountain ridge (silhouette)
            far_ridge = [
                (0, 820), (240, 690), (490, 740), (760, 570), (980, 650),
                (1210, 470), (1440, 590), (1680, 440), (1920, 560), (1920, 1080), (0, 1080),
            ]
            draw.polygon(far_ridge, fill=c3, outline=c2, width=2)
            # Mid-ground ridge with faceted light edge
            mid_ridge = [
                (0, 910), (320, 790), (620, 845), (890, 680), (1140, 755),
                (1390, 595), (1640, 705), (1920, 630), (1920, 1080), (0, 1080),
            ]
            draw.polygon(mid_ridge, fill=roles.surface, outline=c1, width=2)
            # Ridge crest shadow/sunlight facets
            for px, py, bx, by in ((1210, 470, 1320, 640), (1680, 440, 1780, 620), (1390, 595, 1480, 790)):
                draw.line((px, py, bx, by), fill=c1, width=2)
            # Foreground dark alpine slope
            fore_ridge = [
                (0, 990), (420, 900), (840, 955), (1220, 820), (1560, 890), (1920, 790), (1920, 1080), (0, 1080),
            ]
            draw.polygon(fore_ridge, fill=c3, outline=c2, width=2)
            # Dashed expedition route across mountains with waypoint diamonds
            route_pts = [(860, 860), (1020, 780), (1180, 745), (1350, 620), (1540, 645), (1690, 520)]
            for i in range(len(route_pts) - 1):
                x0, y0 = route_pts[i]
                x1, y1 = route_pts[i + 1]
                segs = 8
                for s in range(0, segs, 2):
                    sx0 = x0 + (x1 - x0) * s // segs
                    sy0 = y0 + (y1 - y0) * s // segs
                    sx1 = x0 + (x1 - x0) * (s + 1) // segs
                    sy1 = y0 + (y1 - y0) * (s + 1) // segs
                    draw.line((sx0, sy0, sx1, sy1), fill=roles.primary, width=3)
            for wx, wy in (route_pts[0], route_pts[3], route_pts[-1]):
                draw.polygon([(wx, wy - 9), (wx + 9, wy), (wx, wy + 9), (wx - 9, wy)], fill=roles.primary, outline=roles.surface, width=2)
            # Detailed compass rose in upper-right sky
            _draw_compass_rose(draw, 1520, 290, 160, c_main=c1, c_alt=c2, c_fill=roles.surface)
            # Map coordinate ruler ticks
            for tx in range(SAFE_MARGIN, width - SAFE_MARGIN + 1, 80):
                draw.line((tx, 34, tx, 48), fill=c1, width=2)
                draw.line((tx, height - 48, tx, height - 34), fill=c1, width=2)
        else:
            # HUD: Alpine horizon silhouette & cartographic grid
            far_ridge = [
                (0, 780), (260, 680), (520, 730), (820, 610), (1100, 690),
                (1420, 580), (1700, 660), (1920, 620), (1920, 1080), (0, 1080),
            ]
            draw.polygon(far_ridge, fill=c3, outline=c2, width=2)
            mid_ridge = [
                (0, 880), (380, 800), (740, 845), (1080, 745), (1480, 810), (1920, 750), (1920, 1080), (0, 1080),
            ]
            draw.polygon(mid_ridge, fill=roles.surface, outline=c1, width=1)
            # Subtle topographic rings & reticle
            cx, cy = width // 2, height // 2
            draw.ellipse((cx - 32, cy - 32, cx + 32, cy + 32), outline=c1, width=1)
            draw.line((cx - 16, cy, cx + 16, cy), fill=c1, width=1)
            draw.line((cx, cy - 16, cx, cy + 16), fill=c1, width=1)

    else:  # ORBIT
        if mode == "title":
            # Procedural planet, orbital trajectories, and technical telemetry grid
            for gx in range(SAFE_MARGIN, width - SAFE_MARGIN + 1, 140):
                draw.line((gx, SAFE_MARGIN, gx, height - SAFE_MARGIN), fill=c3, width=1)
            for gy in range(SAFE_MARGIN, height - SAFE_MARGIN + 1, 140):
                draw.line((SAFE_MARGIN, gy, width - SAFE_MARGIN, gy), fill=c3, width=1)
            px, py, pr = 1350, 540, 265
            # Outer orbital rings & telemetry arcs
            for rr, col in ((420, c2), (345, c1)):
                draw.ellipse((px - rr, py - rr, px + rr, py + rr), outline=col, width=1)
            # Procedural planet body + terminator shadow + latitude bands
            draw.ellipse((px - pr, py - pr, px + pr, py + pr), fill=c3, outline=c1, width=2)
            # Lit crescent / planetary continents & atmospheric rim
            draw.pieslice((px - pr, py - pr, px + pr, py + pr), start=115, end=295, fill=roles.surface, outline=c1, width=2)
            # Hatched terminator band (strict palette lines, no gradients)
            for dy in range(-pr + 24, pr - 20, 16):
                half_chord = int(math.sqrt(max(0, pr * pr - dy * dy)))
                draw.line((px - min(half_chord, 42), py + dy, px + min(half_chord, 28), py + dy), fill=c2, width=2)
            # Planetary latitude arcs
            for lat_ry in (70, 145):
                draw.ellipse((px - pr + 12, py - lat_ry, px + pr - 12, py + lat_ry), outline=c1, width=1)
            # Tilted elliptical orbit trajectories
            draw.ellipse((px - 470, py - 150, px + 470, py + 150), outline=c1, width=2)
            draw.ellipse((px - 390, py - 240, px + 390, py + 240), outline=c2, width=1)
            # Satellite nodes + callout lines
            for sx, sy in ((px + 470, py), (px - 320, py - 110), (px + 180, py - 210), (px - 180, py + 220)):
                draw.rectangle((sx - 7, sy - 7, sx + 7, sy + 7), fill=roles.primary, outline=roles.surface, width=2)
                draw.line((sx, sy, sx + 38, sy - 24), fill=c1, width=1)
        else:
            # HUD: Distant orbital planet limb along lower horizon + tactical reticle + perimeter ticks
            for tx in range(SAFE_MARGIN, width - SAFE_MARGIN + 1, 80):
                draw.line((tx, 34, tx, 44), fill=c2, width=1)
                draw.line((tx, height - 44, tx, height - 34), fill=c2, width=1)
            # Planet limb arc in background
            limb_cx, limb_cy, limb_r = width // 2, height + 760, 1080
            draw.ellipse((limb_cx - limb_r, limb_cy - limb_r, limb_cx + limb_r, limb_cy + limb_r), fill=c3, outline=c1, width=2)
            draw.ellipse((limb_cx - limb_r - 28, limb_cy - limb_r - 28, limb_cx + limb_r + 28, limb_cy + limb_r + 28), outline=c2, width=1)
            # Central telemetry reticle
            cx, cy = width // 2, height // 2
            for rr, col in ((64, c2), (24, c1)):
                draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=col, width=1)
            for dx, dy in ((-76, 0), (54, 0), (0, -76), (0, 54)):
                end_x = cx + dx + (22 if dy == 0 else 0)
                end_y = cy + dy + (22 if dx == 0 else 0)
                draw.line((cx + dx, cy + dy, end_x, end_y), fill=c1, width=2)


def _variant_copy(variant: StyleVariant, artwork: dict[str, Any]) -> dict[str, Any]:
    """Provide domain-coherent in-world labels per style variant (no pre-production/HEX tags)."""
    if variant == "NOCTURNE":
        return {
            "game_title": "VESPERA: NOCTURNE",
            "subtitle": "OF ASH, STONE AND SANCTUARY",
            "buttons": ["ENTER SANCTUM", "RELIC CODEX", "SANCTUM RITES"],
            "status_title": "RELIC BEARER",
            "level_badge": "OATH IV",
            "bar_1": ("VITALITY", "840 / 1000"),
            "bar_2": ("AETHER", "68 / 100"),
            "minimap_title": "SANCTUM CRYPT",
            "zone": "CATHEDRAL NAVE // CRYPT IV",
            "objective": "RECOVER THREE RELIC SHARDS (2/3)",
            "slots": ["BLADE", "SIGIL", "WARD", "CHALICE"],
            "hint": "[ENTER] ASCEND    [UP/DOWN] SELECT",
        }
    if variant == "ATLAS":
        return {
            "game_title": "HORIZON ATLAS",
            "subtitle": "EXPEDITION CARTOGRAPHY  ·  HIGHLAND SURVEY",
            "buttons": ["LAUNCH EXPEDITION", "FIELD JOURNAL", "SURVEY GEAR"],
            "status_title": "EXPEDITION LEAD",
            "level_badge": "ALT 2480M",
            "bar_1": ("STAMINA", "840 / 1000"),
            "bar_2": ("WARMTH", "68 / 100"),
            "minimap_title": "TOPO SURVEY",
            "zone": "ALPINE PASS // RIDGE 2480M",
            "objective": "CHART THREE HIGHLAND PEAKS",
            "slots": ["COMPASS", "SURVEY", "CHART", "BEACON"],
            "hint": "46.16 N  ·  6.92 E    [ENTER] EMBARK    [UP/DOWN] SELECT",
        }
    return {
        "game_title": "ORBIT // VECTOR 09",
        "subtitle": "ORBITAL TELEMETRY  //  SECTOR DELTA",
        "buttons": ["INITIATE ORBIT", "TELEMETRY LOG", "SYSTEM ARRAY"],
        "status_title": "SYS-01 // VECTOR 09",
        "level_badge": "NODE 14",
        "bar_1": ("HULL INTEGRITY", "840 / 1000"),
        "bar_2": ("REACTOR OUTPUT", "68 / 100"),
        "minimap_title": "ORBITAL RADAR",
        "zone": "APOGEE 412 KM // NODE DELTA",
        "objective": "STABILIZE SOLAR ARRAY",
        "slots": ["THRUST", "SCAN", "CORE", "PULSE"],
        "hint": "[ENTER] ENGAGE    [UP/DOWN] SELECT",
    }


def resolve_render_roles(palette_entry: dict[str, Any], mode: GenerationMode,
                         guide: RenderGuide | None) -> FunctionalRoles:
    roles = resolve_functional_roles(palette_entry["palette"], palette_entry.get("roles"), mode=mode)
    return replace(roles, text_only_auxiliaries=True) if guide else roles


def draw_scene_background(canvas: Image.Image, variant: StyleVariant, roles: FunctionalRoles,
                          kind: ScreenKind, guide: RenderGuide | None) -> None:
    if not guide or guide.scale == 1:
        draw_background_ornament(ImageDraw.Draw(canvas), *canvas.size, variant, roles, mode=kind)
        return
    width, height = canvas.size
    x0, y0, x1, y1 = guide.motif((0, 0, width, height))
    if kind == "hud" and variant in ("ATLAS", "ORBIT"):
        # A landscape that deliberately bleeds off the screen stays attached
        # to the bottom edge, independently of the guide's focal displacement.
        x0, y0, x1, y1 = 0, height - round(height * guide.scale), width, height
    # Illustrations are authored in this coordinate space. Scale the finished
    # geometry as one unit so fixed orbital radii and mountain points fit.
    with Image.new("RGB", SCREEN_SIZE, roles.surface) as source:
        draw_background_ornament(ImageDraw.Draw(source), *SCREEN_SIZE, variant, roles, mode=kind)
        with source.resize((x1-x0, y1-y0), Image.Resampling.NEAREST) as layer:
            canvas.paste(layer, (x0, y0))
    draw = ImageDraw.Draw(canvas)
    count = round(16*guide.density)
    for index in range(count):
        x = x0+56+(index+1)*(x1-x0-112)//(count+1)
        reach = 11+round(16*guide.geometry)
        draw.line((x, y0+40, x+reach, y0+40+(0 if variant == "ORBIT" else 8)),
                  fill=roles.ornament, width=2)


def render_title_screen(
    artwork: dict[str, Any],
    palette_entry: dict[str, Any],
    variant: ArtDirectionKey = "NOCTURNE",
    mode: GenerationMode = "strict",
    *,
    guide: RenderGuide | None = None,
) -> tuple[Image.Image, list[ContrastEntry], FunctionalRoles]:
    """Render a 1920x1080 title screen with variant-distinct composition."""
    roles = resolve_render_roles(palette_entry, mode, guide)
    if variant in ("SYNAPSE", "ELYSIUM"):
        from app.direction_render import render_direction_title

        return render_direction_title(variant, roles, guide)
    canvas = Image.new("RGB", SCREEN_SIZE, roles.surface)
    draw = ImageDraw.Draw(canvas)
    audit: list[ContrastEntry] = []

    draw_scene_background(canvas, variant, roles, "title", guide)

    # Outer safe-margin frame
    draw.rectangle(
        (SAFE_MARGIN, SAFE_MARGIN, SCREEN_SIZE[0] - SAFE_MARGIN, SCREEN_SIZE[1] - SAFE_MARGIN),
        outline=roles.ornament,
        width=2,
    )

    copy = _variant_copy(variant, artwork)
    if guide:
        copy["game_title"] = guide.content.game_name or copy["game_title"]
        copy["subtitle"] = guide.content.subtitle or copy["subtitle"]
        copy["hint"] = guide.content.universe_name or copy["hint"]
    vfonts = _variant_fonts(variant)
    disp_role, disp_fam = vfonts["display"]
    body_role, body_fam = vfonts["body"]
    mono_role, mono_fam = vfonts["mono"]

    if variant == "NOCTURNE":
        # Ceremonial symmetrical center-axis sanctum composition
        cx = guide.move((960, 0, 960, 0), 116, 0)[0] if guide else SCREEN_SIZE[0] // 2
        plaque_box = (cx - 430, 124, cx + 430, SCREEN_SIZE[1] - 110)
        draw.rectangle(plaque_box, fill=roles.surface, outline=roles.ornament, width=2)
        draw.rectangle(
            (plaque_box[0] + 10, plaque_box[1] + 10, plaque_box[2] - 10, plaque_box[3] - 10),
            outline=roles.ornament_alt,
            width=1,
        )
        # Ceremonial chalice/sunburst diamond crest at top center
        crest_y = 212
        for r, col in ((46, roles.ornament), (30, roles.primary)):
            draw.polygon([(cx, crest_y - r), (cx + r, crest_y), (cx, crest_y + r), (cx - r, crest_y)], outline=col, width=2)
        draw.polygon([(cx, crest_y - 16), (cx + 12, crest_y), (cx, crest_y + 16), (cx - 12, crest_y)], fill=roles.primary)
        draw.line((cx - 180, crest_y, cx - 58, crest_y), fill=roles.ornament, width=2)
        draw.line((cx + 58, crest_y, cx + 180, crest_y), fill=roles.ornament, width=2)

        title_font, _ = fit_font_size(
            copy["game_title"], disp_role, bold=True, start_size=64, min_size=40, max_width=760, family=disp_fam
        )
        if guide and guide.content.game_name:
            title_font = fit_guided_font(copy["game_title"], disp_role, disp_fam, 760, 64, 26, bold=True)
        draw_text_binary(
            canvas,
            (cx, 286),
            copy["game_title"],
            font=title_font,
            fg_rgb=roles.text_on_surface,
            bg_rgb=roles.surface,
            element="title_main_heading",
            audit=audit,
            anchor="mt",
        )
        # Symmetrical ornamental divider
        draw.line((cx - 240, 382, cx + 240, 382), fill=roles.ornament, width=2)
        draw.polygon([(cx, 374), (cx + 8, 382), (cx, 390), (cx - 8, 382)], fill=roles.primary)

        sub_font = get_font(20, role=body_role, bold=False, family=body_fam)
        if guide and guide.content.subtitle:
            sub_font = fit_guided_font(copy["subtitle"], body_role, body_fam, 760, 20, 16)
        draw_text_binary(
            canvas,
            (cx, 412),
            copy["subtitle"],
            font=sub_font,
            fg_rgb=roles.text_muted_on_surface,
            bg_rgb=roles.surface,
            element="title_subtitle_0",
            audit=audit,
            anchor="mt",
        )

        btn_w, btn_h, btn_gap = 520, 68, 24 + (round(14*guide.spacing) if guide else 0)
        btn_y = 508
        for idx, btn_label in enumerate(copy["buttons"]):
            by0 = btn_y + idx * (btn_h + btn_gap)
            draw_button(
                canvas,
                draw,
                (cx - btn_w // 2, by0, cx + btn_w // 2, by0 + btn_h),
                label=btn_label,
                focused=(idx == 0),
                roles=roles,
                variant=variant,
                audit=audit,
                element=f"title_button_{idx}",
            )

        draw_text_binary(
            canvas,
            (cx, plaque_box[3] - 46),
            copy["hint"],
            font=get_font(15, role=mono_role, bold=False, family=mono_fam),
            fg_rgb=roles.text_muted_on_surface,
            bg_rgb=roles.surface,
            element="title_footer_hint",
            audit=audit,
            anchor="mt",
        )
        return canvas, audit, roles

    if variant == "ATLAS":
        # Asymmetric left-anchored cartographic title block; right & lower vista stay open
        col_x0, col_y0 = SAFE_MARGIN + 36, SAFE_MARGIN + 52
        col_x1, col_y1 = 830, 790
        if guide:
            col_x0, col_y0, col_x1, col_y1 = guide.move((col_x0,col_y0,col_x1,col_y1), 100, 56,
                                                       bounds=(76, 78, 1070, 920))
        draw_panel(
            draw,
            (col_x0, col_y0, col_x1, col_y1),
            fill=roles.surface,
            border=roles.ornament,
            accent_bar=roles.primary,
            border_width=2,
            corner_ticks=True,
        )
        draw_text_binary(
            canvas,
            (col_x0 + 36, col_y0 + 36),
            "CARTOGRAPHIC EXPEDITION",
            font=get_font(15, role=mono_role, bold=True, family=mono_fam),
            fg_rgb=roles.text_muted_on_surface,
            bg_rgb=roles.surface,
            element="title_kicker",
            audit=audit,
        )
        title_font, _ = fit_font_size(
            copy["game_title"], disp_role, bold=True, start_size=64, min_size=40, max_width=660, family=disp_fam
        )
        if guide and guide.content.game_name:
            title_font = fit_guided_font(copy["game_title"], disp_role, disp_fam, 660, 64, 26, bold=True)
        draw_text_binary(
            canvas,
            (col_x0 + 36, col_y0 + 82),
            copy["game_title"],
            font=title_font,
            fg_rgb=roles.text_on_surface,
            bg_rgb=roles.surface,
            element="title_main_heading",
            audit=audit,
        )
        draw.rectangle((col_x0 + 36, col_y0 + 172, col_x0 + 300, col_y0 + 176), fill=roles.primary)

        sub_font = get_font(20, role=body_role, bold=False, family=body_fam)
        if guide and guide.content.subtitle:
            sub_font = fit_guided_font(copy["subtitle"], body_role, body_fam, 660, 20, 16)
            sub_lines = [copy["subtitle"]]
        else:
            sub_lines = wrap_text(copy["subtitle"], sub_font, max_width=660, max_lines=2)
        for idx, line in enumerate(sub_lines):
            draw_text_binary(
                canvas,
                (col_x0 + 36, col_y0 + 198 + idx * 30),
                line,
                font=sub_font,
                fg_rgb=roles.text_muted_on_surface,
                bg_rgb=roles.surface,
                element=f"title_subtitle_{idx}",
                audit=audit,
            )

        btn_y = col_y0 + 298
        btn_w, btn_h, btn_gap = 540, 68, 22 + (round(12*guide.spacing) if guide else 0)
        for idx, btn_label in enumerate(copy["buttons"]):
            by0 = btn_y + idx * (btn_h + btn_gap)
            draw_button(
                canvas,
                draw,
                (col_x0 + 36, by0, col_x0 + 36 + btn_w, by0 + btn_h),
                label=btn_label,
                focused=(idx == 0),
                roles=roles,
                variant=variant,
                audit=audit,
                element=f"title_button_{idx}",
            )

        draw_text_binary(
            canvas,
            (col_x0 + 36, col_y1 - 44),
            copy["hint"],
            font=get_font(15, role=mono_role, bold=False, family=mono_fam),
            fg_rgb=roles.text_muted_on_surface,
            bg_rgb=roles.surface,
            element="title_footer_hint",
            audit=audit,
        )
        return canvas, audit, roles

    # ORBIT: Left technical command column with cut-corner silhouette & numbered buttons
    col_x0, col_y0 = SAFE_MARGIN + 36, SAFE_MARGIN + 64
    col_x1, col_y1 = 810, SCREEN_SIZE[1] - SAFE_MARGIN - 64
    if guide:
        col_x0, col_y0, col_x1, col_y1 = guide.move((col_x0,col_y0,col_x1,col_y1), 100, 46,
                                                   bounds=(76, 78, 1050, 1000))
    cut = 28
    draw.polygon(
        [(col_x0, col_y0), (col_x1 - cut, col_y0), (col_x1, col_y0 + cut), (col_x1, col_y1), (col_x0 + cut, col_y1), (col_x0, col_y1 - cut)],
        fill=roles.surface,
        outline=roles.ornament,
        width=2,
    )
    draw.rectangle((col_x0, col_y0, col_x0 + 6, col_y1 - cut), fill=roles.primary)
    draw_text_binary(
        canvas,
        (col_x0 + 36, col_y0 + 38),
        "NAV-SYSTEM // TELEMETRY",
        font=get_font(15, role=mono_role, bold=True, family=mono_fam),
        fg_rgb=roles.text_muted_on_surface,
        bg_rgb=roles.surface,
        element="title_kicker",
        audit=audit,
    )
    title_font, _ = fit_font_size(
        copy["game_title"], disp_role, bold=True, start_size=60, min_size=36, max_width=640, family=disp_fam
    )
    if guide and guide.content.game_name:
        title_font = fit_guided_font(copy["game_title"], disp_role, disp_fam, 640, 60, 26, bold=True)
    draw_text_binary(
        canvas,
        (col_x0 + 36, col_y0 + 84),
        copy["game_title"],
        font=title_font,
        fg_rgb=roles.text_on_surface,
        bg_rgb=roles.surface,
        element="title_main_heading",
        audit=audit,
    )
    draw.rectangle((col_x0 + 36, col_y0 + 172, col_x0 + 320, col_y0 + 176), fill=roles.ornament)

    sub_font = get_font(19, role=mono_role, bold=False, family=mono_fam)
    if guide and guide.content.subtitle:
        sub_font = fit_guided_font(copy["subtitle"], mono_role, mono_fam, 640, 19, 15)
        sub_lines = [copy["subtitle"]]
    else:
        sub_lines = wrap_text(copy["subtitle"], sub_font, max_width=640, max_lines=2)
    for idx, line in enumerate(sub_lines):
        draw_text_binary(
            canvas,
            (col_x0 + 36, col_y0 + 202 + idx * 30),
            line,
            font=sub_font,
            fg_rgb=roles.text_muted_on_surface,
            bg_rgb=roles.surface,
            element=f"title_subtitle_{idx}",
            audit=audit,
        )

    btn_y = col_y0 + 332
    btn_w, btn_h, btn_gap = 560, 70, 24 + (round(14*guide.spacing) if guide else 0)
    for idx, btn_label in enumerate(copy["buttons"]):
        by0 = btn_y + idx * (btn_h + btn_gap)
        draw_button(
            canvas,
            draw,
            (col_x0 + 36, by0, col_x0 + 36 + btn_w, by0 + btn_h),
            label=btn_label,
            focused=(idx == 0),
            roles=roles,
            variant=variant,
            audit=audit,
            element=f"title_button_{idx}",
            index_tag=f"0{idx + 1}",
        )

    draw_text_binary(
        canvas,
        (col_x0 + 36, col_y1 - 46),
        copy["hint"],
        font=get_font(15, role=mono_role, bold=False, family=mono_fam),
        fg_rgb=roles.text_muted_on_surface,
        bg_rgb=roles.surface,
        element="title_footer_hint",
        audit=audit,
    )
    return canvas, audit, roles


def render_hud_screen(
    artwork: dict[str, Any],
    palette_entry: dict[str, Any],
    variant: ArtDirectionKey = "NOCTURNE",
    mode: GenerationMode = "strict",
    *,
    guide: RenderGuide | None = None,
) -> tuple[Image.Image, list[ContrastEntry], FunctionalRoles]:
    """Render a 1920x1080 HUD screen keeping center clear."""
    roles = resolve_render_roles(palette_entry, mode, guide)
    if variant in ("SYNAPSE", "ELYSIUM"):
        from app.direction_render import render_direction_hud

        return render_direction_hud(variant, roles, guide)
    canvas = Image.new("RGB", SCREEN_SIZE, roles.surface)
    draw = ImageDraw.Draw(canvas)
    audit: list[ContrastEntry] = []

    draw_scene_background(canvas, variant, roles, "hud", guide)
    copy = _variant_copy(variant, artwork)
    vfonts = _variant_fonts(variant)
    disp_role, disp_fam = vfonts["display"]
    body_role, body_fam = vfonts["body"]
    mono_role, mono_fam = vfonts["mono"]

    # Optional top-center compass bearing tape for ATLAS
    if variant == "ATLAS":
        tape_box = (SCREEN_SIZE[0] // 2 - 220, SAFE_MARGIN, SCREEN_SIZE[0] // 2 + 220, SAFE_MARGIN + 44)
        draw_panel(draw, tape_box, fill=roles.surface_alt, border=roles.ornament, border_width=2, corner_ticks=False)
        draw_text_binary(
            canvas,
            (SCREEN_SIZE[0] // 2, SAFE_MARGIN + 22),
            "NW   ·   N   ·   NE   ·   042°",
            font=get_font(15, role=mono_role, bold=True, family=mono_fam),
            fg_rgb=roles.text_on_surface_alt,
            bg_rgb=roles.surface_alt,
            element="hud_compass_tape",
            audit=audit,
            anchor="mm",
        )

    # 1. Top-Left Status Panel (Vitality, Energy, Rank/Altitude)
    tl_box = (SAFE_MARGIN, SAFE_MARGIN, SAFE_MARGIN + 460, SAFE_MARGIN + 196)
    if guide:
        tl_box = guide.move(tl_box, 94, 55, bounds=(64, 64, 690, 336))
    draw_panel(
        draw,
        tl_box,
        fill=roles.surface_alt,
        border=roles.ornament,
        accent_bar=roles.primary,
        border_width=2,
        corner_ticks=(variant != "ORBIT"),
    )
    if variant == "NOCTURNE":
        draw.rectangle((tl_box[0] + 6, tl_box[1] + 6, tl_box[2] - 6, tl_box[3] - 6), outline=roles.ornament_alt, width=1)
    hdr_font = get_font(17, role=disp_role if variant == "NOCTURNE" else mono_role, bold=True, family=disp_fam if variant == "NOCTURNE" else mono_fam)
    draw_text_binary(
        canvas,
        (tl_box[0] + 24, tl_box[1] + 18),
        copy["status_title"],
        font=hdr_font,
        fg_rgb=roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element="hud_status_header",
        audit=audit,
    )
    draw_text_binary(
        canvas,
        (tl_box[2] - 20, tl_box[1] + 18),
        copy["level_badge"],
        font=get_font(16, role=mono_role, bold=True, family=mono_fam),
        fg_rgb=roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element="hud_level_badge",
        audit=audit,
        anchor="rt",
    )
    draw_stat_bar(
        canvas,
        draw,
        (tl_box[0] + 24, tl_box[1] + 58, tl_box[2] - 20, tl_box[1] + 106),
        ratio_value=0.84,
        label=copy["bar_1"][0],
        value_text=copy["bar_1"][1],
        roles=roles,
        fill_color=roles.primary,
        audit=audit,
        element="hud_bar_hp",
    )
    draw_stat_bar(
        canvas,
        draw,
        (tl_box[0] + 24, tl_box[1] + 124, tl_box[2] - 20, tl_box[1] + 172),
        ratio_value=0.68,
        label=copy["bar_2"][0],
        value_text=copy["bar_2"][1],
        roles=roles,
        fill_color=roles.ornament,
        audit=audit,
        element="hud_bar_energy",
    )

    # 2. Top-Right Schematic Minimap
    mm_size = 224
    tr_box = (SCREEN_SIZE[0] - SAFE_MARGIN - mm_size - 32, SAFE_MARGIN, SCREEN_SIZE[0] - SAFE_MARGIN, SAFE_MARGIN + mm_size + 52)
    if guide:
        tr_box = guide.move(tr_box, 94, 55, bounds=(1390, 64, 1856, 420))
    draw_panel(
        draw,
        tr_box,
        fill=roles.surface_alt,
        border=roles.ornament,
        accent_bar=None,
        border_width=2,
        corner_ticks=(variant != "ORBIT"),
    )
    draw_text_binary(
        canvas,
        (tr_box[0] + 16, tr_box[1] + 12),
        copy["minimap_title"],
        font=get_font(15, role=mono_role, bold=True, family=mono_fam),
        fg_rgb=roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element="hud_minimap_title",
        audit=audit,
    )
    map_box = (tr_box[0] + 16, tr_box[1] + 40, tr_box[2] - 16, tr_box[3] - 14)
    draw.rectangle(map_box, fill=roles.surface, outline=roles.ornament, width=2)
    mx = (map_box[0] + map_box[2]) // 2
    my = (map_box[1] + map_box[3]) // 2
    if variant == "NOCTURNE":
        draw.rectangle((mx - 62, my - 52, mx + 12, my + 22), outline=roles.ornament, width=2)
        draw.rectangle((mx + 12, my - 22, mx + 66, my + 50), outline=roles.ornament, width=2)
        draw.line((mx - 62, my + 22, mx - 20, my + 62), fill=roles.ornament, width=2)
    elif variant == "ATLAS":
        for rad in (82, 54, 28):
            draw.ellipse((mx - rad, my - rad, mx + rad, my + rad), outline=roles.ornament, width=2)
        draw.line((mx - 74, my + 44, mx + 52, my - 56), fill=roles.primary, width=2)
        draw.line((mx - 90, my, mx + 90, my), fill=roles.ornament_alt, width=1)
        draw.line((mx, my - 90, mx, my + 90), fill=roles.ornament_alt, width=1)
    else:
        for r in (84, 52, 22):
            draw.ellipse((mx - r, my - r, mx + r, my + r), outline=roles.ornament, width=2)
        draw.line((mx - 88, my, mx + 88, my), fill=roles.ornament_alt, width=1)
        draw.line((mx, my - 88, mx, my + 88), fill=roles.ornament_alt, width=1)
        for bx, by in ((mx + 50, my - 38), (mx - 64, my + 32)):
            draw.rectangle((bx - 4, by - 4, bx + 4, by + 4), fill=roles.ornament)
    # Player marker
    draw.polygon([(mx, my - 9), (mx + 8, my + 7), (mx - 8, my + 7)], fill=roles.primary)

    # 3. Bottom-Left 4 Relic / Gear / Module Slots
    slot_size = 104
    slot_gap = 16 + (round(15*guide.spacing) if guide else 0)
    slots_w = 4 * slot_size + 3 * slot_gap + 40
    bl_box = (SAFE_MARGIN, SCREEN_SIZE[1] - SAFE_MARGIN - 162, SAFE_MARGIN + slots_w, SCREEN_SIZE[1] - SAFE_MARGIN)
    if guide:
        bl_box = guide.move(bl_box, 94, 62, bounds=(64, 750, 800, 1016))
    draw_panel(
        draw,
        bl_box,
        fill=roles.surface_alt,
        border=roles.ornament,
        accent_bar=roles.primary,
        border_width=2,
        corner_ticks=(variant != "ORBIT"),
    )
    for idx in range(4):
        sx0 = bl_box[0] + 22 + idx * (slot_size + slot_gap)
        sy0 = bl_box[1] + 18
        sx1, sy1 = sx0 + slot_size, sy0 + slot_size
        is_active = idx == 0
        slot_bg = roles.primary if is_active else roles.surface
        slot_fg = roles.text_on_primary if is_active else roles.text_on_surface
        slot_outline = roles.graphic(roles.text_on_surface, slot_bg) if is_active else roles.ornament
        if variant == "ORBIT":
            cut_s = 12
            draw.polygon(
                [(sx0, sy0), (sx1 - cut_s, sy0), (sx1, sy0 + cut_s), (sx1, sy1), (sx0 + cut_s, sy1), (sx0, sy1 - cut_s)],
                fill=slot_bg,
                outline=slot_outline,
                width=3 if is_active else 2,
            )
        else:
            draw.rectangle((sx0, sy0, sx1, sy1), fill=slot_bg, outline=slot_outline, width=3 if is_active else 2)
        draw_procedural_icon(
            draw,
            (sx0 + sx1) // 2,
            (sy0 + sy1) // 2,
            radius=24,
            icon_index=idx,
            variant=variant,
            color=roles.graphic(slot_fg, slot_bg),
            bg_color=slot_bg,
        )
        key_txt = f"0{idx + 1}" if variant == "ORBIT" else f"{idx + 1}"
        draw_text_binary(
            canvas,
            (sx0 + 8, sy0 + 6),
            key_txt,
            font=get_font(13, role=mono_role, bold=True, family=mono_fam),
            fg_rgb=slot_fg,
            bg_rgb=slot_bg,
            element=f"hud_slot_key_{idx}",
            audit=audit,
        )
        draw_text_binary(
            canvas,
            ((sx0 + sx1) // 2, sy1 + 10),
            copy["slots"][idx],
            font=get_font(14, role=mono_role, bold=True, family=mono_fam),
            fg_rgb=roles.text_on_surface_alt,
            bg_rgb=roles.surface_alt,
            element=f"hud_slot_label_{idx}",
            audit=audit,
            anchor="mt",
        )

    # 4. Bottom-Right Objective & Telemetry Panel (no HEX / CMA # tags)
    br_box = (SCREEN_SIZE[0] - SAFE_MARGIN - 480, SCREEN_SIZE[1] - SAFE_MARGIN - 162, SCREEN_SIZE[0] - SAFE_MARGIN, SCREEN_SIZE[1] - SAFE_MARGIN)
    if guide:
        br_box = guide.move(br_box, 94, 62, bounds=(1190, 750, 1856, 1016))
    draw_panel(
        draw,
        br_box,
        fill=roles.surface_alt,
        border=roles.ornament,
        accent_bar=roles.ornament,
        border_width=2,
        corner_ticks=(variant != "ORBIT"),
    )
    draw_text_binary(
        canvas,
        (br_box[0] + 22, br_box[1] + 18),
        copy["zone"],
        font=get_font(16, role=mono_role, bold=True, family=mono_fam),
        fg_rgb=roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element="hud_zone_label",
        audit=audit,
    )
    draw_text_binary(
        canvas,
        (br_box[0] + 22, br_box[1] + 52),
        f"OBJ: {copy['objective']}",
        font=get_font(18, role=body_role, bold=True, family=body_fam),
        fg_rgb=roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element="hud_objective_text",
        audit=audit,
    )
    # Variant-styled telemetry / progress divider bar (no HEX / CMA metadata)
    bar_y0, bar_y1 = br_box[1] + 102, br_box[1] + 122
    total_bar_w = br_box[2] - br_box[0] - 44
    draw.rectangle((br_box[0] + 22, bar_y0, br_box[0] + 22 + total_bar_w, bar_y1), fill=roles.surface, outline=roles.ornament, width=1)
    fill_frac = 0.67 if variant == "NOCTURNE" else (0.54 if variant == "ATLAS" else 0.78)
    draw.rectangle((br_box[0] + 25, bar_y0 + 3, br_box[0] + 25 + int((total_bar_w - 6) * fill_frac), bar_y1 - 3), fill=roles.primary)
    status_footer = (
        "SANCTUM SEAL // ACTIVE" if variant == "NOCTURNE"
        else ("BEARING 042° NE // WIND 12 KT" if variant == "ATLAS" else "LINK NOMINAL // SIGNAL 98%")
    )
    draw_text_binary(
        canvas,
        (br_box[0] + 22, br_box[1] + 130),
        status_footer,
        font=get_font(13, role=mono_role, bold=False, family=mono_fam),
        fg_rgb=roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element="hud_footer_status",
        audit=audit,
    )

    return canvas, audit, roles


def render_basic_poster(
    artwork: dict[str, Any],
    palette_entry: dict[str, Any],
    artwork_image: Image.Image,
    variant: ArtDirectionKey = "NOCTURNE",
) -> tuple[Image.Image, list[ContrastEntry]]:
    """Render a 1240x1754 chromatic poster showing full uncropped artwork & credits."""
    if variant in ("SYNAPSE", "ELYSIUM"):
        from app.direction_print import render_direction_poster

        return render_direction_poster(artwork, palette_entry, artwork_image, variant, POSTER_SIZE)
    canvas = Image.new("RGB", POSTER_SIZE, POSTER_BG)
    draw = ImageDraw.Draw(canvas)
    audit: list[ContrastEntry] = []

    margin = 72
    content_w = POSTER_SIZE[0] - 2 * margin  # 1096

    def _draw_aa_text(
        pos: tuple[int, int],
        text: str,
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
        fg: tuple[int, int, int],
        bg: tuple[int, int, int],
        element: str,
        anchor: str = "lt",
    ) -> None:
        ratio = round(contrast_ratio(bg, fg), 4)
        audit.append(
            ContrastEntry(
                element=element,
                bg_hex=f"#{bg[0]:02X}{bg[1]:02X}{bg[2]:02X}",
                fg_hex=f"#{fg[0]:02X}{fg[1]:02X}{fg[2]:02X}",
                ratio=ratio,
                passes_aa=ratio >= MIN_TEXT_CONTRAST,
            )
        )
        draw.text(pos, text, font=font, fill=fg, anchor=anchor)

    # Top editorial header
    _draw_aa_text(
        (margin, 52),
        "PALETTE FORGE STUDIO // CHROMATIC SPECIMEN",
        get_font(16, role="mono", bold=True),
        POSTER_MUTED,
        POSTER_BG,
        "poster_kicker",
    )
    _draw_aa_text(
        (POSTER_SIZE[0] - margin, 52),
        f"ACC. {artwork.get('accession_number') or 'N/A'}",
        get_font(16, role="mono", bold=False),
        POSTER_MUTED,
        POSTER_BG,
        "poster_accession_top",
        anchor="rt",
    )
    draw.line((margin, 86, POSTER_SIZE[0] - margin, 86), fill=POSTER_BORDER, width=2)

    # Full uncropped artwork frame
    frame_box = (margin, 112, POSTER_SIZE[0] - margin, 940)
    draw.rectangle(frame_box, fill=POSTER_CARD, outline=POSTER_BORDER, width=2)
    pad_img = 24
    avail_w = (frame_box[2] - frame_box[0]) - 2 * pad_img
    avail_h = (frame_box[3] - frame_box[1]) - 2 * pad_img
    src = artwork_image.convert("RGB")
    scale = min(avail_w / src.width, avail_h / src.height)
    new_w = max(1, int(round(src.width * scale)))
    new_h = max(1, int(round(src.height * scale)))
    resized = src.resize((new_w, new_h), Image.Resampling.LANCZOS)
    paste_x = frame_box[0] + (frame_box[2] - frame_box[0] - new_w) // 2
    paste_y = frame_box[1] + (frame_box[3] - frame_box[1] - new_h) // 2
    canvas.paste(resized, (paste_x, paste_y))

    # Artwork metadata block
    meta_y = 972
    title_str = str(artwork.get("title") or "Untitled")
    title_font, _ = fit_font_size(title_str, "serif", bold=True, start_size=38, min_size=24, max_width=content_w)
    title_lines = wrap_text(title_str, title_font, max_width=content_w, max_lines=2)
    for idx, line in enumerate(title_lines):
        _draw_aa_text(
            (margin, meta_y + idx * 44),
            line,
            title_font,
            POSTER_TEXT,
            POSTER_BG,
            f"poster_title_{idx}",
        )

    artist_y = meta_y + len(title_lines) * 44 + 10
    artist_str = str(artwork.get("artist") or "Unknown")
    year_val = artwork.get("creation_date_earliest")
    year_str = f"{int(year_val)}" if year_val is not None and str(year_val) != "nan" else "Date unknown"
    dept_str = str(artwork.get("department") or "Collection")

    sub_font = get_font(20, role="sans", bold=False)
    artist_lines = wrap_text(f"{artist_str}  ·  {year_str}", sub_font, max_width=content_w, max_lines=2)
    for idx, line in enumerate(artist_lines):
        _draw_aa_text(
            (margin, artist_y + idx * 28),
            line,
            sub_font,
            POSTER_MUTED,
            POSTER_BG,
            f"poster_artist_{idx}",
        )

    dept_y = artist_y + len(artist_lines) * 28 + 6
    _draw_aa_text(
        (margin, dept_y),
        f"Department: {dept_str}   |   ID: {artwork['id']}",
        get_font(16, role="mono", bold=False),
        POSTER_MUTED,
        POSTER_BG,
        "poster_dept",
    )

    # Proportional color strip
    strip_y0 = 1210
    strip_y1 = 1274
    cursor_x = margin
    for idx, item in enumerate(palette_entry["palette"]):
        seg_w = int(round(content_w * float(item["share"])))
        if idx == len(palette_entry["palette"]) - 1:
            seg_w = (margin + content_w) - cursor_x
        if seg_w > 0:
            draw.rectangle((cursor_x, strip_y0, cursor_x + seg_w, strip_y1), fill=_rgb_tuple(item["rgb"]))
            cursor_x += seg_w
    draw.rectangle((margin, strip_y0, margin + content_w, strip_y1), outline=POSTER_BORDER, width=2)

    # 5 Swatch cards with HEX + percentage + role tag
    swatch_y0 = 1308
    swatch_gap = 18
    swatch_w = (content_w - 4 * swatch_gap) // 5
    swatch_h = 256
    roles_dict = palette_entry.get("roles", {})
    inv_roles: dict[str, list[str]] = {}
    for role_name, hex_val in roles_dict.items():
        inv_roles.setdefault(str(hex_val).upper(), []).append(role_name.upper())

    for idx, item in enumerate(palette_entry["palette"]):
        sx0 = margin + idx * (swatch_w + swatch_gap)
        sx1 = sx0 + swatch_w
        sy1 = swatch_y0 + swatch_h
        draw.rectangle((sx0, swatch_y0, sx1, sy1), fill=POSTER_CARD, outline=POSTER_BORDER, width=2)
        draw.rectangle((sx0 + 12, swatch_y0 + 12, sx1 - 12, swatch_y0 + 148), fill=_rgb_tuple(item["rgb"]), outline=POSTER_BORDER, width=1)
        hex_str = str(item["hex"]).upper()
        pct_str = f"{float(item['share']) * 100:.1f}%"
        role_tags = " / ".join(inv_roles.get(hex_str, ["SUPPORT"]))
        _draw_aa_text((sx0 + 14, swatch_y0 + 164), hex_str, get_font(20, role="mono", bold=True), POSTER_TEXT, POSTER_CARD, f"poster_swatch_hex_{idx}")
        _draw_aa_text((sx0 + 14, swatch_y0 + 194), pct_str, get_font(18, role="mono", bold=False), POSTER_MUTED, POSTER_CARD, f"poster_swatch_pct_{idx}")
        _draw_aa_text((sx0 + 14, swatch_y0 + 224), role_tags, get_font(13, role="mono", bold=True), POSTER_MUTED, POSTER_CARD, f"poster_swatch_role_{idx}")

    # Credits footer
    draw.line((margin, 1624, POSTER_SIZE[0] - margin, 1624), fill=POSTER_BORDER, width=2)
    _draw_aa_text(
        (margin, 1648),
        f"CREDIT: Cleveland Museum of Art Open Access ({artwork.get('share_license_status', 'CC0')})  ·  Accession {artwork.get('accession_number')}",
        get_font(16, role="sans", bold=False),
        POSTER_TEXT,
        POSTER_BG,
        "poster_credit_line",
    )
    _draw_aa_text(
        (margin, 1680),
        f"K-means RGB k=5 (seed=42, w=80)  ·  Roles: dark={roles_dict.get('dark')}  light={roles_dict.get('light')}  accent={roles_dict.get('accent')}",
        get_font(15, role="mono", bold=False),
        POSTER_MUTED,
        POSTER_BG,
        "poster_roles_footer",
    )

    return canvas, audit


def image_to_png_bytes(img: Image.Image) -> bytes:
    """Encode a PIL image to lossless PNG bytes in memory."""
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def save_png_atomic(img: Image.Image, dest_path: os.PathLike | str) -> None:
    """Save a PIL image as PNG atomically."""
    from pathlib import Path

    path = Path(dest_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".png.tmp")
    img.save(tmp_path, format="PNG")
    os.replace(tmp_path, path)


def verify_strict_palette_pixels(
    img: Image.Image,
    palette: Sequence[dict[str, Any]],
    allowed_extra_rgbs: Sequence[tuple[int, int, int]] = (),
) -> set[tuple[int, int, int]]:
    """Return any RGB colors found in opaque pixels that are NOT in the allowed palette."""
    allowed = {_rgb_tuple(item["rgb"]) for item in palette} | set(allowed_extra_rgbs)
    if img.mode == "RGBA":
        pixels = img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata()
        present = {
            (r, g, b)
            for (r, g, b, a) in pixels
            if a != 0
        }
    else:
        rgb_img = img.convert("RGB")
        pixels = rgb_img.get_flattened_data() if hasattr(rgb_img, "get_flattened_data") else rgb_img.getdata()
        present = set(pixels)
    return present - allowed
