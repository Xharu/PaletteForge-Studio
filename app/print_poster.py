"""High-resolution A4 300 DPI editorial Print Studio renderer."""

from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Any, Sequence

from PIL import Image, ImageDraw, ImageFont

from app.art_directions import ArtDirectionKey
from app.contrast import MIN_TEXT_CONTRAST, contrast_ratio
from app.render import (
    ContrastEntry,
    _rgb_tuple,
    fit_font_size,
    get_font,
    wrap_text,
)

PRINT_SIZE: tuple[int, int] = (2480, 3508)
PRINT_DPI: tuple[int, int] = (300, 300)
PRINT_MARGIN: int = 120


def image_to_png_bytes_dpi(
    img: Image.Image,
    dpi: tuple[int, int] = PRINT_DPI,
) -> bytes:
    """Encode a PIL image to PNG bytes with explicit DPI metadata (pHYs chunk)."""
    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=dpi)
    return buf.getvalue()


def save_png_atomic_dpi(
    img: Image.Image,
    dest_path: os.PathLike | str,
    dpi: tuple[int, int] = PRINT_DPI,
) -> None:
    """Save a PIL image atomically as PNG with explicit DPI metadata."""
    path = Path(dest_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".png.tmp")
    img.save(tmp_path, format="PNG", dpi=dpi)
    os.replace(tmp_path, path)


def _paste_fitted_artwork(
    canvas: Image.Image,
    artwork_image: Image.Image,
    box: tuple[int, int, int, int],
    padding: int = 28,
) -> tuple[int, int, int, int]:
    """Fit full uncropped artwork inside box while preserving aspect ratio."""
    x0, y0, x1, y1 = box
    avail_w = max(1, (x1 - x0) - 2 * padding)
    avail_h = max(1, (y1 - y0) - 2 * padding)
    src = artwork_image.convert("RGB")
    scale = min(avail_w / src.width, avail_h / src.height)
    new_w = max(1, int(round(src.width * scale)))
    new_h = max(1, int(round(src.height * scale)))
    resized = src.resize((new_w, new_h), Image.Resampling.LANCZOS)
    px = x0 + (x1 - x0 - new_w) // 2
    py = y0 + (y1 - y0 - new_h) // 2
    canvas.paste(resized, (px, py))
    return (px, py, px + new_w, py + new_h)


def _format_year(artwork: dict[str, Any]) -> str:
    val = artwork.get("creation_date_earliest")
    if val is None or str(val).lower() == "nan":
        return "Date unknown"
    try:
        return str(int(val))
    except (TypeError, ValueError):
        return str(val)


def _inv_roles(palette_entry: dict[str, Any]) -> dict[str, list[str]]:
    roles_dict = palette_entry.get("roles", {})
    inv: dict[str, list[str]] = {}
    for role_name, hex_val in roles_dict.items():
        inv.setdefault(str(hex_val).upper(), []).append(role_name.upper())
    return inv


def _make_drawer(
    draw: ImageDraw.ImageDraw,
    audit: list[ContrastEntry],
):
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

    return _draw_aa_text


def _render_nocturne_print(
    artwork: dict[str, Any],
    palette_entry: dict[str, Any],
    artwork_image: Image.Image,
) -> tuple[Image.Image, list[ContrastEntry]]:
    """NOCTURNE: classical museum chiaroscuro archival plate."""
    bg = (16, 17, 20)
    surface = (24, 26, 30)
    border = (64, 68, 76)
    brass = (182, 152, 102)
    text = (243, 239, 231)
    muted = (182, 186, 194)

    w, h = PRINT_SIZE
    m = PRINT_MARGIN
    content_w = w - 2 * m
    canvas = Image.new("RGB", PRINT_SIZE, bg)
    draw = ImageDraw.Draw(canvas)
    audit: list[ContrastEntry] = []
    draw_text = _make_drawer(draw, audit)

    # Outer double archival plate border
    draw.rectangle((m - 24, m - 24, w - m + 24, h - m + 24), outline=border, width=2)
    draw.rectangle((m - 12, m - 12, w - m + 12, h - m + 12), outline=brass, width=2)

    # Centered classical header
    cx = w // 2
    draw_text(
        (cx, m + 16),
        "CLEVELAND MUSEUM OF ART  ·  ARCHIVAL CHROMATIC PLATE",
        get_font(24, role="mono", bold=True),
        brass,
        bg,
        "nocturne_kicker",
        anchor="mt",
    )
    draw_text(
        (cx, m + 56),
        f"EDITION I  //  NOCTURNE  //  ACC. {artwork.get('accession_number') or 'N/A'}",
        get_font(20, role="mono", bold=False),
        muted,
        bg,
        "nocturne_subkicker",
        anchor="mt",
    )
    draw.line((m + 180, m + 102, w - m - 180, m + 102), fill=brass, width=2)

    # Tall central framed painting with double passe-partout
    frame_box = (m + 70, m + 140, w - m - 70, m + 1780)
    draw.rectangle(frame_box, fill=surface, outline=brass, width=3)
    draw.rectangle(
        (frame_box[0] + 18, frame_box[1] + 18, frame_box[2] - 18, frame_box[3] - 18),
        outline=border,
        width=2,
    )
    _paste_fitted_artwork(canvas, artwork_image, frame_box, padding=48)

    # Centered classic serif title & metadata
    title_str = str(artwork.get("title") or "Untitled")
    title_font, _ = fit_font_size(
        title_str, "serif", bold=True, start_size=68, min_size=40, max_width=content_w - 80
    )
    title_lines = wrap_text(title_str, title_font, max_width=content_w - 80, max_lines=2)
    ty = m + 1840
    for idx, line in enumerate(title_lines):
        draw_text(
            (cx, ty + idx * 80),
            line,
            title_font,
            text,
            bg,
            f"nocturne_title_{idx}",
            anchor="mt",
        )

    meta_y = ty + len(title_lines) * 80 + 24
    artist_str = str(artwork.get("artist") or "Unknown")
    year_str = _format_year(artwork)
    dept_str = str(artwork.get("department") or "Collection")
    draw_text(
        (cx, meta_y),
        f"{artist_str}  ·  {year_str}",
        get_font(34, role="serif", bold=False),
        muted,
        bg,
        "nocturne_artist",
        anchor="mt",
    )
    draw_text(
        (cx, meta_y + 52),
        f"{dept_str}  ·  CMA ID {artwork['id']}",
        get_font(24, role="mono", bold=False),
        muted,
        bg,
        "nocturne_dept",
        anchor="mt",
    )

    # Proportional spectrum bar
    strip_y0 = m + 2160
    strip_y1 = strip_y0 + 76
    cursor_x = m + 40
    strip_w = content_w - 80
    palette = palette_entry["palette"]
    for idx, item in enumerate(palette):
        seg_w = int(round(strip_w * float(item["share"])))
        if idx == len(palette) - 1:
            seg_w = (m + 40 + strip_w) - cursor_x
        if seg_w > 0:
            draw.rectangle(
                (cursor_x, strip_y0, cursor_x + seg_w, strip_y1),
                fill=_rgb_tuple(item["rgb"]),
            )
            cursor_x += seg_w
    draw.rectangle((m + 40, strip_y0, m + 40 + strip_w, strip_y1), outline=brass, width=2)

    # 5 tall vertical specimen columns
    col_y0 = strip_y1 + 56
    col_h = 560
    gap = 32
    col_w = (strip_w - 4 * gap) // 5
    inv = _inv_roles(palette_entry)

    for idx, item in enumerate(palette):
        sx0 = m + 40 + idx * (col_w + gap)
        sx1 = sx0 + col_w
        sy1 = col_y0 + col_h
        draw.rectangle((sx0, col_y0, sx1, sy1), fill=surface, outline=border, width=2)
        draw.rectangle(
            (sx0 + 20, col_y0 + 20, sx1 - 20, col_y0 + 340),
            fill=_rgb_tuple(item["rgb"]),
            outline=brass,
            width=1,
        )
        hex_str = str(item["hex"]).upper()
        pct_str = f"{float(item['share']) * 100:.1f}%"
        role_tag = " / ".join(inv.get(hex_str, ["SUPPORT"]))
        scx = (sx0 + sx1) // 2
        draw_text(
            (scx, col_y0 + 378),
            hex_str,
            get_font(34, role="mono", bold=True),
            text,
            surface,
            f"nocturne_hex_{idx}",
            anchor="mt",
        )
        draw_text(
            (scx, col_y0 + 432),
            pct_str,
            get_font(28, role="mono", bold=False),
            muted,
            surface,
            f"nocturne_pct_{idx}",
            anchor="mt",
        )
        draw_text(
            (scx, col_y0 + 486),
            role_tag,
            get_font(20, role="mono", bold=True),
            brass,
            surface,
            f"nocturne_role_{idx}",
            anchor="mt",
        )

    # Colophon footer
    foot_y = h - m - 110
    draw.line((m + 40, foot_y - 24, w - m - 40, foot_y - 24), fill=border, width=2)
    draw_text(
        (cx, foot_y),
        f"PUBLIC DOMAIN ({artwork.get('share_license_status', 'CC0')})  ·  CLEVELAND MUSEUM OF ART OPEN ACCESS",
        get_font(24, role="sans", bold=True),
        text,
        bg,
        "nocturne_credit_1",
        anchor="mt",
    )
    draw_text(
        (cx, foot_y + 42),
        f"A4 PRINT SPECIMEN (2480x3508 PX · 300 DPI)  ·  K-MEANS RGB K=5  ·  ACCESSION {artwork.get('accession_number')}",
        get_font(20, role="mono", bold=False),
        muted,
        bg,
        "nocturne_credit_2",
        anchor="mt",
    )
    return canvas, audit


def _render_atlas_print(
    artwork: dict[str, Any],
    palette_entry: dict[str, Any],
    artwork_image: Image.Image,
) -> tuple[Image.Image, list[ContrastEntry]]:
    """ATLAS: cartographic landscape edition on warm archival vellum."""
    bg = (243, 239, 231)
    surface = (232, 226, 214)
    border = (150, 143, 130)
    accent_ink = (122, 68, 32)
    text = (24, 27, 30)
    muted = (72, 78, 86)

    w, h = PRINT_SIZE
    m = PRINT_MARGIN
    content_w = w - 2 * m
    canvas = Image.new("RGB", PRINT_SIZE, bg)
    draw = ImageDraw.Draw(canvas)
    audit: list[ContrastEntry] = []
    draw_text = _make_drawer(draw, audit)

    # Top cartographic coordinate bar
    draw.rectangle((m, m, w - m, m + 92), fill=surface, outline=border, width=2)
    draw_text(
        (m + 28, m + 26),
        f"ATLAS SURVEY // CMA-{artwork['id']}",
        get_font(24, role="mono", bold=True),
        accent_ink,
        surface,
        "atlas_top_left",
    )
    draw_text(
        (w - m - 28, m + 26),
        f"ACC. {artwork.get('accession_number') or 'N/A'}  |  A4 300 DPI",
        get_font(24, role="mono", bold=False),
        text,
        surface,
        "atlas_top_right",
        anchor="rt",
    )

    # Wide hero painting frame with cartographic tick marks
    frame_box = (m, m + 128, w - m, m + 1880)
    draw.rectangle(frame_box, fill=surface, outline=border, width=3)
    for tx in range(m + 160, w - m, 220):
        draw.line((tx, frame_box[1], tx, frame_box[1] + 14), fill=border, width=2)
        draw.line((tx, frame_box[3] - 14, tx, frame_box[3]), fill=border, width=2)
    _paste_fitted_artwork(canvas, artwork_image, frame_box, padding=36)

    # Two-column lower editorial grid (left: metadata & spectrum, right: vertical swatch table)
    split_y = m + 1930
    left_w = 1280
    right_x0 = m + left_w + 56
    right_w = content_w - left_w - 56

    title_str = str(artwork.get("title") or "Untitled")
    title_font, _ = fit_font_size(
        title_str, "serif", bold=True, start_size=64, min_size=36, max_width=left_w
    )
    title_lines = wrap_text(title_str, title_font, max_width=left_w, max_lines=3)
    for idx, line in enumerate(title_lines):
        draw_text(
            (m, split_y + idx * 74),
            line,
            title_font,
            text,
            bg,
            f"atlas_title_{idx}",
        )

    info_y = split_y + len(title_lines) * 74 + 28
    artist_str = str(artwork.get("artist") or "Unknown")
    year_str = _format_year(artwork)
    dept_str = str(artwork.get("department") or "Collection")
    culture_str = str(artwork.get("culture") or "Unspecified")

    artist_lines = wrap_text(artist_str, get_font(32, role="sans", bold=True), max_width=left_w, max_lines=2)
    for idx, line in enumerate(artist_lines):
        draw_text(
            (m, info_y + idx * 42),
            line,
            get_font(32, role="sans", bold=True),
            text,
            bg,
            f"atlas_artist_{idx}",
        )

    spec_y = info_y + len(artist_lines) * 42 + 24
    draw.line((m, spec_y, m + left_w, spec_y), fill=border, width=2)
    draw_text((m, spec_y + 24), f"DATE        {year_str}", get_font(24, role="mono"), muted, bg, "atlas_year")
    draw_text((m, spec_y + 66), f"DEPARTMENT  {dept_str}", get_font(24, role="mono"), muted, bg, "atlas_dept")
    draw_text((m, spec_y + 108), f"CULTURE     {culture_str}", get_font(24, role="mono"), muted, bg, "atlas_culture")
    draw_text(
        (m, spec_y + 150),
        f"LICENSE     {artwork.get('share_license_status', 'CC0')} (Cleveland Museum of Art)",
        get_font(24, role="mono", bold=True),
        accent_ink,
        bg,
        "atlas_license",
    )

    # Proportional bar on left column bottom
    bar_y0 = h - m - 270
    bar_y1 = bar_y0 + 88
    cursor_x = m
    palette = palette_entry["palette"]
    for idx, item in enumerate(palette):
        seg_w = int(round(left_w * float(item["share"])))
        if idx == len(palette) - 1:
            seg_w = (m + left_w) - cursor_x
        if seg_w > 0:
            draw.rectangle((cursor_x, bar_y0, cursor_x + seg_w, bar_y1), fill=_rgb_tuple(item["rgb"]))
            cursor_x += seg_w
    draw.rectangle((m, bar_y0, m + left_w, bar_y1), outline=border, width=2)
    draw_text(
        (m, bar_y1 + 20),
        "PROPORTIONAL CHROMATIC DISTRIBUTION (K-MEANS K=5)",
        get_font(20, role="mono", bold=True),
        muted,
        bg,
        "atlas_bar_caption",
    )

    # Right column: vertical cartographic swatch legend
    inv = _inv_roles(palette_entry)
    row_h = 192
    row_gap = 20
    for idx, item in enumerate(palette):
        ry0 = split_y + idx * (row_h + row_gap)
        ry1 = ry0 + row_h
        draw.rectangle((right_x0, ry0, right_x0 + right_w, ry1), fill=surface, outline=border, width=2)
        draw.rectangle(
            (right_x0 + 18, ry0 + 18, right_x0 + 174, ry1 - 18),
            fill=_rgb_tuple(item["rgb"]),
            outline=border,
            width=1,
        )
        hex_str = str(item["hex"]).upper()
        rgb = item["rgb"]
        pct_str = f"{float(item['share']) * 100:.1f}%"
        role_tag = " / ".join(inv.get(hex_str, ["SUPPORT"]))
        tx = right_x0 + 204
        draw_text((tx, ry0 + 26), f"{hex_str}   {pct_str}", get_font(30, role="mono", bold=True), text, surface, f"atlas_sw_hex_{idx}")
        draw_text((tx, ry0 + 78), f"RGB ({rgb[0]}, {rgb[1]}, {rgb[2]})", get_font(22, role="mono"), muted, surface, f"atlas_sw_rgb_{idx}")
        draw_text((tx, ry0 + 122), f"ROLE: {role_tag}", get_font(20, role="mono", bold=True), accent_ink, surface, f"atlas_sw_role_{idx}")

    # Cartographic footer
    foot_y = h - m - 70
    draw.line((m, foot_y - 20, w - m, foot_y - 20), fill=border, width=2)
    draw_text(
        (m, foot_y),
        "PALETTE FORGE STUDIO  ·  HORIZON ATLAS EDITION",
        get_font(22, role="mono", bold=True),
        text,
        bg,
        "atlas_footer_l",
    )
    draw_text(
        (w - m, foot_y),
        "2480 x 3508 PX  ·  300 DPI  ·  CC0",
        get_font(22, role="mono"),
        muted,
        bg,
        "atlas_footer_r",
        anchor="rt",
    )
    return canvas, audit


def _render_orbit_print(
    artwork: dict[str, Any],
    palette_entry: dict[str, Any],
    artwork_image: Image.Image,
) -> tuple[Image.Image, list[ContrastEntry]]:
    """ORBIT: modern minimalist Swiss-grid geometric specimen."""
    bg = (14, 16, 20)
    surface = (22, 25, 31)
    border = (52, 58, 68)
    cyan_muted = (154, 198, 224)
    text = (242, 244, 248)
    muted = (176, 184, 196)

    w, h = PRINT_SIZE
    m = PRINT_MARGIN
    content_w = w - 2 * m
    canvas = Image.new("RGB", PRINT_SIZE, bg)
    draw = ImageDraw.Draw(canvas)
    audit: list[ContrastEntry] = []
    draw_text = _make_drawer(draw, audit)

    # Top Swiss modular header
    draw_text(
        (m, m),
        f"ORBIT // VECTOR 09  ·  SPECIMEN #{artwork['id']}",
        get_font(26, role="mono", bold=True),
        cyan_muted,
        bg,
        "orbit_kicker",
    )
    draw_text(
        (w - m, m),
        f"A4 / 300 DPI / {artwork.get('accession_number') or 'N/A'}",
        get_font(24, role="mono"),
        muted,
        bg,
        "orbit_top_right",
        anchor="rt",
    )
    # Minimalist geometric crosshair top-right
    cx_orb, cy_orb = w - m - 28, m + 76
    draw.ellipse((cx_orb - 22, cy_orb - 22, cx_orb + 22, cy_orb + 22), outline=border, width=2)
    draw.line((cx_orb - 34, cy_orb, cx_orb + 34, cy_orb), fill=cyan_muted, width=2)
    draw.line((cx_orb, cy_orb - 34, cx_orb, cy_orb + 34), fill=cyan_muted, width=2)
    draw.line((m, m + 124, w - m, m + 124), fill=border, width=2)

    # Asymmetric split: left vertical telemetry rail (500 px) + right hero artwork
    rail_w = 500
    rail_x0 = m
    art_x0 = m + rail_w + 48
    zone_y0 = m + 164
    zone_y1 = m + 2180

    palette = palette_entry["palette"]
    inv = _inv_roles(palette_entry)
    mod_gap = 28
    mod_h = (zone_y1 - zone_y0 - 4 * mod_gap) // 5

    for idx, item in enumerate(palette):
        my0 = zone_y0 + idx * (mod_h + mod_gap)
        my1 = my0 + mod_h
        draw.rectangle((rail_x0, my0, rail_x0 + rail_w, my1), fill=surface, outline=border, width=2)
        draw.rectangle(
            (rail_x0 + 20, my0 + 20, rail_x0 + rail_w - 20, my0 + 184),
            fill=_rgb_tuple(item["rgb"]),
            outline=border,
            width=1,
        )
        hex_str = str(item["hex"]).upper()
        pct_str = f"{float(item['share']) * 100:.1f}%"
        role_tag = " / ".join(inv.get(hex_str, ["NODE"]))
        draw_text(
            (rail_x0 + 24, my0 + 210),
            f"0{idx + 1}  {hex_str}",
            get_font(30, role="mono", bold=True),
            text,
            surface,
            f"orbit_hex_{idx}",
        )
        draw_text(
            (rail_x0 + 24, my0 + 258),
            f"SHARE {pct_str}",
            get_font(24, role="mono"),
            muted,
            surface,
            f"orbit_pct_{idx}",
        )
        draw_text(
            (rail_x0 + 24, my0 + 302),
            role_tag,
            get_font(20, role="mono", bold=True),
            cyan_muted,
            surface,
            f"orbit_role_{idx}",
        )

    art_box = (art_x0, zone_y0, w - m, zone_y1)
    draw.rectangle(art_box, fill=surface, outline=border, width=2)
    _paste_fitted_artwork(canvas, artwork_image, art_box, padding=36)

    # Lower minimalist typographic band
    band_y = zone_y1 + 56
    draw.line((m, band_y - 24, w - m, band_y - 24), fill=border, width=2)
    title_str = str(artwork.get("title") or "Untitled")
    title_font, _ = fit_font_size(
        title_str, "sans", bold=True, start_size=72, min_size=40, max_width=content_w
    )
    title_lines = wrap_text(title_str, title_font, max_width=content_w, max_lines=2)
    for idx, line in enumerate(title_lines):
        draw_text((m, band_y + idx * 82), line, title_font, text, bg, f"orbit_title_{idx}")

    meta_y = band_y + len(title_lines) * 82 + 24
    artist_str = str(artwork.get("artist") or "Unknown")
    year_str = _format_year(artwork)
    dept_str = str(artwork.get("department") or "Collection")
    draw_text(
        (m, meta_y),
        f"{artist_str}  //  {year_str}  //  {dept_str}",
        get_font(30, role="sans", bold=False),
        muted,
        bg,
        "orbit_meta",
    )

    # Thin geometric spectrum strip
    strip_y0 = h - m - 230
    strip_y1 = strip_y0 + 52
    cursor_x = m
    for idx, item in enumerate(palette):
        seg_w = int(round(content_w * float(item["share"])))
        if idx == len(palette) - 1:
            seg_w = (m + content_w) - cursor_x
        if seg_w > 0:
            draw.rectangle((cursor_x, strip_y0, cursor_x + seg_w, strip_y1), fill=_rgb_tuple(item["rgb"]))
            cursor_x += seg_w
    draw.rectangle((m, strip_y0, w - m, strip_y1), outline=border, width=2)

    # Colophon
    foot_y = h - m - 110
    draw_text(
        (m, foot_y),
        f"LICENSE: {artwork.get('share_license_status', 'CC0')}  ·  CLEVELAND MUSEUM OF ART OPEN ACCESS",
        get_font(24, role="mono", bold=True),
        text,
        bg,
        "orbit_credit_1",
    )
    draw_text(
        (m, foot_y + 44),
        "PALETTE FORGE STUDIO  ·  2480x3508 PX  ·  300 DPI  ·  K-MEANS RGB K=5",
        get_font(20, role="mono"),
        muted,
        bg,
        "orbit_credit_2",
    )
    return canvas, audit


def render_print_poster(
    artwork: dict[str, Any],
    palette_entry: dict[str, Any],
    artwork_image: Image.Image,
    variant: ArtDirectionKey = "NOCTURNE",
) -> tuple[Image.Image, list[ContrastEntry]]:
    """Render a 2480x3508 A4 300 DPI editorial poster differentiated by variant."""
    if variant in ("SYNAPSE", "ELYSIUM"):
        from app.direction_print import render_direction_poster

        return render_direction_poster(artwork, palette_entry, artwork_image, variant, PRINT_SIZE)
    if variant == "ATLAS":
        return _render_atlas_print(artwork, palette_entry, artwork_image)
    if variant == "ORBIT":
        return _render_orbit_print(artwork, palette_entry, artwork_image)
    return _render_nocturne_print(artwork, palette_entry, artwork_image)
