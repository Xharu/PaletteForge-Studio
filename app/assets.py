"""Game Asset Kit generator: Inventory Card (512x768 RGBA), Loading (1920x1080), Atlas (1024x1024 RGBA), Manifest & ZIP."""

from __future__ import annotations

import io
import json
import zipfile
from dataclasses import asdict
from app.render import SAFE_MARGIN
from typing import Any, Iterable, Literal, Sequence

from PIL import Image, ImageDraw

from app.art_directions import ArtDirectionKey
from app.guidance import RenderGuide
from app.contrast import MIN_TEXT_CONTRAST, evaluate_palette_contrast
from app.render import (
    SCREEN_SIZE,
    ContrastEntry,
    FunctionalRoles,
    GenerationMode,
    PaletteContrastError,
    StyleVariant,
    _variant_copy,
    _variant_fonts,
    draw_scene_background,
    draw_button,
    draw_panel,
    draw_procedural_icon,
    draw_stat_bar,
    draw_text_binary,
    fit_font_size,
    fit_guided_font,
    get_font,
    image_to_png_bytes,
    resolve_functional_roles,
    resolve_render_roles,
    verify_strict_palette_pixels,
)

AssetKind = Literal["card", "loading", "components"]

CARD_SIZE = (512, 768)
ATLAS_SIZE = (1024, 1024)
ASSET_VERSION = "1.0"
ZIP_FIXED_TIMESTAMP = (2026, 1, 1, 0, 0, 0)


def _card_copy(variant: StyleVariant) -> dict[str, Any]:
    """Provide domain-coherent inventory card copy per style variant."""
    if variant == "NOCTURNE":
        return {
            "header": "RELIC // TIER III",
            "name": "ASHEN CHALICE",
            "class_tag": "SANCTUM ARTIFACT",
            "stats": [("SANCTITY", "+42"), ("WARD", "+18"), ("WEIGHT", "2.4")],
            "footer": "BOUND TO THE CATHEDRAL",
            "icon_index": 3,
        }
    if variant == "ATLAS":
        return {
            "header": "SURVEY // MK II",
            "name": "BRASS ASTROLABE",
            "class_tag": "FIELD INSTRUMENT",
            "stats": [("RANGE", "4.8 KM"), ("BEARING", "+12%"), ("MASS", "1.1")],
            "footer": "ALPINE CARTOGRAPHY CORPS",
            "icon_index": 0,
        }
    return {
        "header": "MOD-04 // CORE",
        "name": "SOLAR CAPACITOR",
        "class_tag": "ORBITAL HARDWARE",
        "stats": [("OUTPUT", "980 MW"), ("SHIELD", "+24"), ("MASS", "3.6")],
        "footer": "VECTOR 09 TELEMETRY",
        "icon_index": 2,
    }


def _loading_copy(variant: StyleVariant) -> dict[str, Any]:
    """Provide static 72% loading mockup copy per style variant."""
    base = _variant_copy(variant, {})
    if variant == "NOCTURNE":
        tip = "TIP: RELICS ATTUNED TO DARKNESS RESTORE AETHER FASTER IN THE CRYPT."
    elif variant == "ATLAS":
        tip = "TIP: ALIGN THE COMPASS BEARING WITH HIGHLAND PEAKS BEFORE CROSSING RIDGES."
    else:
        tip = "TIP: MONITOR APOGEE TELEMETRY TO PREVENT SOLAR ARRAY DRIFT IN SECTOR DELTA."
    return {
        "title": base["game_title"],
        "subtitle": base["subtitle"],
        "status": "LOADING WORLD ASSETS... 72% (MOCKUP)",
        "tip": tip,
    }


def render_inventory_card(
    artwork: dict[str, Any],
    palette_entry: dict[str, Any],
    variant: ArtDirectionKey = "NOCTURNE",
    mode: GenerationMode = "strict",
    *,
    guide: RenderGuide | None = None,
) -> tuple[Image.Image, list[ContrastEntry], FunctionalRoles]:
    """Render a 512x768 RGBA inventory card with real transparency."""
    roles = resolve_render_roles(palette_entry, mode, guide)
    if variant in ("SYNAPSE", "ELYSIUM"):
        from app.direction_render import render_direction_card

        return render_direction_card(variant, roles, CARD_SIZE, guide)
    canvas = Image.new("RGBA", CARD_SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    audit: list[ContrastEntry] = []

    vfonts = _variant_fonts(variant)
    disp_role, disp_fam = vfonts["display"]
    body_role, body_fam = vfonts["body"]
    mono_role, mono_fam = vfonts["mono"]
    copy = _card_copy(variant)
    if guide:
        copy["name"] = guide.content.item_name or copy["name"]
        copy["footer"] = guide.content.description or copy["footer"]

    w, h = CARD_SIZE
    pad = 16
    x0, y0, x1, y1 = pad, pad, w - pad, h - pad

    if variant == "NOCTURNE":
        tip = 28
        outer_poly = [
            (x0 + tip, y0), (x1 - tip, y0), (x1, y0 + tip),
            (x1, y1 - tip), (x1 - tip, y1), (x0 + tip, y1),
            (x0, y1 - tip), (x0, y0 + tip),
        ]
        draw.polygon(outer_poly, fill=(*roles.surface, 255), outline=(*roles.ornament, 255), width=3)
        inner_poly = [
            (x0 + tip + 8, y0 + 10), (x1 - tip - 8, y0 + 10), (x1 - 10, y0 + tip + 8),
            (x1 - 10, y1 - tip - 8), (x1 - tip - 8, y1 - 10), (x0 + tip + 8, y1 - 10),
            (x0 + 10, y1 - tip - 8), (x0 + 10, y0 + tip + 8),
        ]
        draw.polygon(inner_poly, outline=(*roles.ornament_alt, 255), width=1)
    elif variant == "ORBIT":
        cut = 28
        outer_poly = [(x0, y0), (x1 - cut, y0), (x1, y0 + cut), (x1, y1), (x0 + cut, y1), (x0, y1 - cut)]
        draw.polygon(outer_poly, fill=(*roles.surface, 255), outline=(*roles.ornament, 255), width=3)
        draw.rectangle((x0, y0, x0 + 8, y1 - cut), fill=(*roles.primary, 255))
    else:  # ATLAS
        draw.rectangle((x0, y0, x1, y1), fill=(*roles.surface, 255), outline=(*roles.ornament, 255), width=3)
        draw.rectangle((x0 + 10, y0 + 10, x1 - 10, y1 - 10), outline=(*roles.ornament_alt, 255), width=1)
        for cx, cy, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            draw.line((cx, cy, cx + dx * 20, cy), fill=(*roles.primary, 255), width=4)
            draw.line((cx, cy, cx, cy + dy * 20), fill=(*roles.primary, 255), width=4)

    # Header band
    hdr_box = (x0 + 26, y0 + 26, x1 - 26, y0 + 68)
    draw.rectangle(hdr_box, fill=(*roles.surface_alt, 255), outline=(*roles.ornament, 255), width=1)
    draw_text_binary(
        canvas,
        ((hdr_box[0] + hdr_box[2]) // 2, (hdr_box[1] + hdr_box[3]) // 2),
        copy["header"],
        font=get_font(15, role=mono_role, bold=True, family=mono_fam),
        fg_rgb=roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element="card_header",
        audit=audit,
        anchor="mm",
    )

    # Central artwork/emblem showcase box
    art_box = (x0 + 36, y0 + 88, x1 - 36, y0 + 364)
    draw.rectangle(art_box, fill=(*roles.surface_alt, 255), outline=(*roles.ornament, 255), width=2)
    acx = (art_box[0] + art_box[2]) // 2
    acy = (art_box[1] + art_box[3]) // 2
    if guide:
        acx, acy, _, _ = guide.move((acx, acy, acx, acy), 40, 34)
    radius = round(96*guide.scale) if guide else 96
    inner = radius-22
    draw.ellipse((acx-radius, acy-radius, acx+radius, acy+radius), fill=(*roles.surface, 255), outline=(*roles.primary, 255), width=2)
    draw.ellipse((acx-inner, acy-inner, acx+inner, acy+inner), outline=(*roles.ornament, 255), width=1)
    draw_procedural_icon(
        draw,
        acx,
        acy,
        radius=round(radius/2),
        icon_index=int(copy["icon_index"]),
        variant=variant,
        color=roles.graphic(roles.text_on_surface, roles.surface),
        bg_color=roles.surface,
    )

    # Item Title & Class Tag
    name_font, _ = fit_font_size(copy["name"], disp_role, bold=True, start_size=30, min_size=20, max_width=(w - 100), family=disp_fam)
    if guide and guide.content.item_name:
        name_font = fit_guided_font(copy["name"], disp_role, disp_fam, w-100, 30, 18, bold=True)
    draw_text_binary(
        canvas,
        (w // 2, y0 + 388),
        copy["name"],
        font=name_font,
        fg_rgb=roles.text_on_surface,
        bg_rgb=roles.surface,
        element="card_title",
        audit=audit,
        anchor="mt",
    )
    draw_text_binary(
        canvas,
        (w // 2, y0 + 432),
        copy["class_tag"],
        font=get_font(15, role=mono_role, bold=True, family=mono_fam),
        fg_rgb=roles.text_muted_on_surface,
        bg_rgb=roles.surface,
        element="card_class_tag",
        audit=audit,
        anchor="mt",
    )

    # 3 Attribute rows on solid surface_alt backing
    stat_y = y0 + 476
    for idx, (stat_lbl, stat_val) in enumerate(copy["stats"]):
        sy0 = stat_y + idx * 54
        sbox = (x0 + 36, sy0, x1 - 36, sy0 + 42)
        draw.rectangle(sbox, fill=(*roles.surface_alt, 255), outline=(*roles.ornament, 255), width=1)
        draw_text_binary(
            canvas,
            (sbox[0] + 16, (sbox[1] + sbox[3]) // 2),
            stat_lbl,
            font=get_font(15, role=mono_role, bold=True, family=mono_fam),
            fg_rgb=roles.text_on_surface_alt,
            bg_rgb=roles.surface_alt,
            element=f"card_stat_label_{idx}",
            audit=audit,
            anchor="lm",
        )
        draw_text_binary(
            canvas,
            (sbox[2] - 16, (sbox[1] + sbox[3]) // 2),
            stat_val,
            font=get_font(16, role=mono_role, bold=True, family=mono_fam),
            fg_rgb=roles.text_on_surface_alt,
            bg_rgb=roles.surface_alt,
            element=f"card_stat_value_{idx}",
            audit=audit,
            anchor="rm",
        )

    # Footer
    if guide and guide.content.description:
        from app.direction_render import draw_fitted_text

        draw_fitted_text(canvas, (x0+57, y1-43, x1-57, y1-10), copy["footer"],
                         (body_role, body_fam), 16, "card_footer", roles.text_muted_on_surface,
                         roles.surface, audit, align="center", bold=False, max_lines=2)
    else:
        draw_text_binary(
            canvas, (w // 2, y1 - 32), copy["footer"],
            font=get_font(13, role=body_role, bold=False, family=body_fam),
            fg_rgb=roles.text_muted_on_surface, bg_rgb=roles.surface, element="card_footer",
            audit=audit, anchor="mm",
        )
    return canvas, audit, roles


def render_loading_screen(
    artwork: dict[str, Any],
    palette_entry: dict[str, Any],
    variant: ArtDirectionKey = "NOCTURNE",
    mode: GenerationMode = "strict",
    *,
    guide: RenderGuide | None = None,
) -> tuple[Image.Image, list[ContrastEntry], FunctionalRoles]:
    """Render a 1920x1080 static 72% mockup loading screen."""
    roles = resolve_render_roles(palette_entry, mode, guide)
    if variant in ("SYNAPSE", "ELYSIUM"):
        from app.direction_render import render_direction_loading

        return render_direction_loading(variant, roles, guide)
    canvas = Image.new("RGB", SCREEN_SIZE, roles.surface)
    draw = ImageDraw.Draw(canvas)
    audit: list[ContrastEntry] = []

    draw_scene_background(canvas, variant, roles, "title", guide)
    draw.rectangle(
        (SAFE_MARGIN, SAFE_MARGIN, SCREEN_SIZE[0] - SAFE_MARGIN, SCREEN_SIZE[1] - SAFE_MARGIN),
        outline=roles.ornament,
        width=2,
    )

    copy = _loading_copy(variant)
    if guide:
        copy["title"] = guide.content.game_name or guide.content.universe_name or copy["title"]
        copy["subtitle"] = guide.content.subtitle or copy["subtitle"]
    vfonts = _variant_fonts(variant)
    disp_role, disp_fam = vfonts["display"]
    body_role, body_fam = vfonts["body"]
    mono_role, mono_fam = vfonts["mono"]

    cx, cy = SCREEN_SIZE[0] // 2, SCREEN_SIZE[1] // 2
    if guide:
        cx = guide.move((cx, 0, cx, 0), 150, 0)[0]
    panel_box = (cx - 460, 210, cx + 460, SCREEN_SIZE[1] - 190)
    draw_panel(
        draw,
        panel_box,
        fill=roles.surface,
        border=roles.ornament,
        accent_bar=roles.primary if variant != "NOCTURNE" else None,
        border_width=2,
        corner_ticks=True,
    )

    # Original procedural emblem
    emblem_y = 326
    radius = round(56*guide.scale) if guide else 56
    draw.ellipse((cx-radius, emblem_y-radius, cx+radius, emblem_y+radius), fill=roles.surface_alt, outline=roles.primary, width=2)
    draw_procedural_icon(
        draw,
        cx,
        emblem_y,
        radius=radius-26,
        icon_index=3 if variant == "NOCTURNE" else (0 if variant == "ATLAS" else 2),
        variant=variant,
        color=roles.graphic(roles.text_on_surface_alt, roles.surface_alt),
        bg_color=roles.surface_alt,
    )

    title_font, _ = fit_font_size(copy["title"], disp_role, bold=True, start_size=56, min_size=34, max_width=820, family=disp_fam)
    if guide and (guide.content.game_name or guide.content.universe_name):
        title_font = fit_guided_font(copy["title"], disp_role, disp_fam, 820, 56, 26, bold=True)
    draw_text_binary(
        canvas,
        (cx, 412),
        copy["title"],
        font=title_font,
        fg_rgb=roles.text_on_surface,
        bg_rgb=roles.surface,
        element="loading_title",
        audit=audit,
        anchor="mt",
    )
    draw_text_binary(
        canvas,
        (cx, 488),
        copy["subtitle"],
        font=(fit_guided_font(copy["subtitle"], body_role, body_fam, 820, 18, 14)
              if guide and guide.content.subtitle else get_font(18, role=body_role, bold=False, family=body_fam)),
        fg_rgb=roles.text_muted_on_surface,
        bg_rgb=roles.surface,
        element="loading_subtitle",
        audit=audit,
        anchor="mt",
    )

    # Static 72% progress bar inside solid surface_alt box
    prog_box = (cx - 340, 566, cx + 340, 654)
    draw.rectangle(prog_box, fill=roles.surface_alt, outline=roles.ornament, width=1)
    draw_stat_bar(
        canvas,
        draw,
        (prog_box[0] + 20, prog_box[1] + 14, prog_box[2] - 20, prog_box[3] - 14),
        ratio_value=0.72,
        label=copy["status"],
        value_text="72%",
        roles=roles,
        fill_color=roles.primary,
        audit=audit,
        element="loading_progress_bar",
    )

    # Tip box
    tip_box = (cx - 380, 704, cx + 380, 810)
    draw.rectangle(tip_box, fill=roles.surface_alt, outline=roles.ornament_alt, width=1)
    draw_text_binary(
        canvas,
        (cx, (tip_box[1] + tip_box[3]) // 2),
        copy["tip"],
        font=get_font(15, role=mono_role, bold=False, family=mono_fam),
        fg_rgb=roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element="loading_tip",
        audit=audit,
        anchor="mm",
    )
    return canvas, audit, roles


def render_components_atlas(
    artwork: dict[str, Any],
    palette_entry: dict[str, Any],
    variant: ArtDirectionKey = "NOCTURNE",
    mode: GenerationMode = "strict",
    *,
    guide: RenderGuide | None = None,
) -> tuple[Image.Image, list[ContrastEntry], FunctionalRoles, list[dict[str, Any]]]:
    """Render a 1024x1024 RGBA UI component atlas with >=16px separation and declared bboxes."""
    roles = resolve_render_roles(palette_entry, mode, guide)
    if variant in ("SYNAPSE", "ELYSIUM"):
        from app.direction_render import render_direction_atlas

        return render_direction_atlas(variant, roles, ATLAS_SIZE, guide)
    canvas = Image.new("RGBA", ATLAS_SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    audit: list[ContrastEntry] = []

    vfonts = _variant_fonts(variant)
    mono_role, mono_fam = vfonts["mono"]
    copy = _variant_copy(variant, artwork)
    components_manifest: list[dict[str, Any]] = []

    def _register(name: str, box: tuple[int, int, int, int], kind: str) -> None:
        x0, y0, x1, y1 = box
        components_manifest.append(
            {
                "name": name,
                "kind": kind,
                "x": x0,
                "y": y0,
                "width": x1 - x0,
                "height": y1 - y0,
            }
        )

    # 1. Normal button (32, 32, 472, 104)
    btn_norm = (32, 32, 472, 104)
    draw_button(
        canvas,
        draw,
        btn_norm,
        label=copy["buttons"][1],
        focused=False,
        roles=roles,
        variant=variant,
        audit=audit,
        element="atlas_button_normal",
        index_tag="02" if variant == "ORBIT" else None,
    )
    _register("button_normal", btn_norm, "button")

    # 2. Focused button (32, 128, 472, 200) - 24px gap
    btn_foc = (32, 128, 472, 200)
    draw_button(
        canvas,
        draw,
        btn_foc,
        label=copy["buttons"][0],
        focused=True,
        roles=roles,
        variant=variant,
        audit=audit,
        element="atlas_button_focused",
        index_tag="01" if variant == "ORBIT" else None,
    )
    _register("button_focused", btn_foc, "button")

    # 3. Primary UI panel (512, 32, 992, 252) - 40px horizontal gap from buttons
    panel_box = (512, 32, 992, 252)
    draw_panel(
        draw,
        panel_box,
        fill=roles.surface_alt,
        border=roles.ornament,
        accent_bar=roles.primary,
        border_width=2,
        corner_ticks=(variant != "ORBIT"),
    )
    draw_text_binary(
        canvas,
        (panel_box[0] + 24, panel_box[1] + 24),
        f"{variant} // PANEL CONTAINER",
        font=get_font(16, role=mono_role, bold=True, family=mono_fam),
        fg_rgb=roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element="atlas_panel_header",
        audit=audit,
    )
    draw_text_binary(
        canvas,
        (panel_box[0] + 24, panel_box[1] + 64),
        copy["objective"],
        font=get_font(17, role=mono_role, bold=False, family=mono_fam),
        fg_rgb=roles.text_on_surface_alt,
        bg_rgb=roles.surface_alt,
        element="atlas_panel_body",
        audit=audit,
    )
    _register("panel_primary", panel_box, "panel")

    # 4. Stat bar HP (32, 240, 472, 320) -> backed by surface_alt plate
    bar1_plate = (32, 240, 472, 320)
    draw.rectangle(bar1_plate, fill=(*roles.surface_alt, 255), outline=(*roles.ornament, 255), width=2)
    draw_stat_bar(
        canvas,
        draw,
        (bar1_plate[0] + 16, bar1_plate[1] + 14, bar1_plate[2] - 16, bar1_plate[3] - 14),
        ratio_value=0.84,
        label=copy["bar_1"][0],
        value_text=copy["bar_1"][1],
        roles=roles,
        fill_color=roles.primary,
        audit=audit,
        element="atlas_bar_hp",
    )
    _register("stat_bar_primary", bar1_plate, "bar")

    # 5. Stat bar Energy (32, 344, 472, 424) - 24px gap
    bar2_plate = (32, 344, 472, 424)
    draw.rectangle(bar2_plate, fill=(*roles.surface_alt, 255), outline=(*roles.ornament, 255), width=2)
    draw_stat_bar(
        canvas,
        draw,
        (bar2_plate[0] + 16, bar2_plate[1] + 14, bar2_plate[2] - 16, bar2_plate[3] - 14),
        ratio_value=0.68,
        label=copy["bar_2"][0],
        value_text=copy["bar_2"][1],
        roles=roles,
        fill_color=roles.ornament,
        audit=audit,
        element="atlas_bar_energy",
    )
    _register("stat_bar_secondary", bar2_plate, "bar")

    # 6. Status badge pill (512, 284, 752, 340)
    badge_box = (512, 284, 752, 340)
    draw.rectangle(badge_box, fill=(*roles.primary, 255),
                   outline=(*roles.graphic(roles.text_on_surface, roles.primary), 255), width=2)
    draw_text_binary(
        canvas,
        ((badge_box[0] + badge_box[2]) // 2, (badge_box[1] + badge_box[3]) // 2),
        copy["level_badge"],
        font=get_font(16, role=mono_role, bold=True, family=mono_fam),
        fg_rgb=roles.text_on_primary,
        bg_rgb=roles.primary,
        element="atlas_badge_pill",
        audit=audit,
        anchor="mm",
    )
    _register("badge_pill", badge_box, "badge")

    # 7. Active & Idle inventory slots (512, 372) and (664, 372) - 24px gap
    for idx, (slot_name, is_active, sx0) in enumerate(
        (("slot_active", True, 512), ("slot_idle", False, 664))
    ):
        sbox = (sx0, 372, sx0 + 128, 500)
        s_bg = roles.primary if is_active else roles.surface
        s_fg = roles.text_on_primary if is_active else roles.text_on_surface
        draw.rectangle(sbox, fill=(*s_bg, 255), outline=(*roles.ornament, 255), width=3 if is_active else 2)
        draw_procedural_icon(
            draw,
            (sbox[0] + sbox[2]) // 2,
            (sbox[1] + sbox[3]) // 2,
            radius=30,
            icon_index=idx,
            variant=variant,
            color=roles.graphic(s_fg, s_bg),
            bg_color=s_bg,
        )
        _register(slot_name, sbox, "slot")

    # 8. Four standalone 128x128 icons at y=540 (gap 24px horizontally)
    for idx in range(4):
        ix0 = 32 + idx * (128 + 24)
        ibox = (ix0, 540, ix0 + 128, 668)
        if guide:
            ibox = guide.move(ibox, 24, 34, bounds=(16, 524, 1008, 760))
            # A uniform bounded shift preserves the 24 px separation of this row.
        draw.rectangle(ibox, fill=(*roles.surface, 255), outline=(*roles.ornament, 255), width=2)
        draw_procedural_icon(
            draw,
            (ibox[0] + ibox[2]) // 2,
            (ibox[1] + ibox[3]) // 2,
            radius=round(34*guide.scale) if guide else 34,
            icon_index=idx,
            variant=variant,
            color=roles.graphic(roles.text_on_surface, roles.surface),
            bg_color=roles.surface,
        )
        draw_text_binary(
            canvas,
            (ibox[0] + 10, ibox[3] - 10),
            copy["slots"][idx],
            font=get_font(12, role=mono_role, bold=True, family=mono_fam),
            fg_rgb=roles.text_on_surface,
            bg_rgb=roles.surface,
            element=f"atlas_icon_label_{idx}",
            audit=audit,
            anchor="lb",
        )
        _register(f"icon_{copy['slots'][idx].lower()}", ibox, "icon")

    return canvas, audit, roles, components_manifest


def build_contrast_report(
    artwork_id: int,
    palette_entry: dict[str, Any],
    min_ratio: float = MIN_TEXT_CONTRAST,
) -> dict[str, Any]:
    """Return full pairwise WCAG contrast report and resolved functional roles."""
    eval_res = evaluate_palette_contrast(palette_entry["palette"], min_ratio=min_ratio)
    from app.contrast import contrast_ratio
    items = list(palette_entry["palette"])
    pairs = []
    for i, bg in enumerate(items):
        for j, fg in enumerate(items):
            if i == j:
                continue
            ratio = contrast_ratio(bg["rgb"], fg["rgb"])
            pairs.append({"bg": str(bg["hex"]), "fg": str(fg["hex"]), "ratio": round(ratio, 4), "passes_aa": ratio >= min_ratio})
    best = eval_res["best_pair"]
    best_pair = None if best is None else {"bg": best["bg_hex"], "fg": best["fg_hex"], "ratio": best["ratio"], "passes_aa": best["passes_aa"]}

    functional_roles_dict: dict[str, str] | None = None
    if eval_res["accessible"]:
        roles = resolve_functional_roles(palette_entry["palette"], palette_entry.get("roles"), min_ratio=min_ratio)
        functional_roles_dict = {
            "surface": roles.to_hex(roles.surface),
            "surface_alt": roles.to_hex(roles.surface_alt),
            "primary": roles.to_hex(roles.primary),
            "ornament": roles.to_hex(roles.ornament),
            "ornament_alt": roles.to_hex(roles.ornament_alt),
            "text_on_surface": roles.to_hex(roles.text_on_surface),
            "text_muted_on_surface": roles.to_hex(roles.text_muted_on_surface),
            "text_on_surface_alt": roles.to_hex(roles.text_on_surface_alt),
            "text_on_primary": roles.to_hex(roles.text_on_primary),
        }

    return {
        "id": int(artwork_id),
        "accessible": bool(eval_res["accessible"]),
        "min_required": float(min_ratio),
        "max_ratio": float(eval_res["max_ratio"]),
        "best_pair": best_pair,
        "functional_roles": functional_roles_dict,
        "pairs": pairs,
    }


def build_credits_metadata(artwork: dict[str, Any]) -> dict[str, Any]:
    """Build CC0 credits.json metadata for an artwork."""
    year_val = artwork.get("creation_date_earliest")
    return {
        "id": int(artwork["id"]),
        "accession_number": str(artwork.get("accession_number") or ""),
        "title": str(artwork.get("title") or "Untitled"),
        "artist": str(artwork.get("artist") or "Unknown"),
        "creation_date_earliest": int(year_val) if year_val is not None and str(year_val) != "nan" else None,
        "department": artwork.get("department"),
        "culture": artwork.get("culture"),
        "license": str(artwork.get("share_license_status") or artwork.get("license") or "CC0"),
        "source": "Cleveland Museum of Art Open Access",
    }


def pack_asset_zip(files: Iterable[tuple[str, bytes]]) -> bytes:
    """Pack already-named kit members with the historic reproducible timestamp."""
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        for filename, payload in files:
            entry = zipfile.ZipInfo(filename=filename, date_time=ZIP_FIXED_TIMESTAMP)
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, payload)
    return zip_buf.getvalue()


def build_asset_kit_bundle(
    artwork: dict[str, Any],
    palette_entry: dict[str, Any],
    variant: ArtDirectionKey = "NOCTURNE",
    mode: GenerationMode = "strict",
) -> dict[str, Any]:
    """Render all 3 kit assets in memory, verify palette & contrast, and pack deterministic ZIP."""
    card_img, card_audit, roles = render_inventory_card(artwork, palette_entry, variant=variant, mode=mode)
    loading_img, loading_audit, _ = render_loading_screen(artwork, palette_entry, variant=variant, mode=mode)
    atlas_img, atlas_audit, _, components_manifest = render_components_atlas(
        artwork, palette_entry, variant=variant, mode=mode
    )

    allowed_extra = tuple(
        (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))
        for h in roles.auxiliary_colors
    )
    for label, img in (("card", card_img), ("loading", loading_img), ("components", atlas_img)):
        extra = verify_strict_palette_pixels(
            img,
            palette_entry["palette"],
            allowed_extra_rgbs=allowed_extra,
        )
        if extra:
            raise AssertionError(
                f"Palette violation ({mode}) in {label} for artwork {artwork['id']}: {len(extra)} extra RGBs"
            )

    card_bytes = image_to_png_bytes(card_img)
    loading_bytes = image_to_png_bytes(loading_img)
    atlas_bytes = image_to_png_bytes(atlas_img)

    credits = build_credits_metadata(artwork)
    all_audits = [*card_audit, *loading_audit, *atlas_audit]
    manifest = {
        "artwork_id": int(artwork["id"]),
        "variant": variant,
        "generation_mode": mode,
        "strict_five_colors": mode == "strict" and len(roles.auxiliary_colors) == 0,
        "asset_version": ASSET_VERSION,
        "palette_hex": [str(item["hex"]).upper() for item in palette_entry["palette"]],
        "auxiliary_colors": list(roles.auxiliary_colors),
        "functional_roles": {
            "surface": roles.to_hex(roles.surface),
            "surface_alt": roles.to_hex(roles.surface_alt),
            "primary": roles.to_hex(roles.primary),
            "text_on_surface": roles.to_hex(roles.text_on_surface),
            "text_on_surface_alt": roles.to_hex(roles.text_on_surface_alt),
            "text_on_primary": roles.to_hex(roles.text_on_primary),
        },
        "files": [
            {
                "filename": "card.png",
                "width": CARD_SIZE[0],
                "height": CARD_SIZE[1],
                "format": "PNG",
                "mode": "RGBA",
            },
            {
                "filename": "loading.png",
                "width": SCREEN_SIZE[0],
                "height": SCREEN_SIZE[1],
                "format": "PNG",
                "mode": "RGB",
            },
            {
                "filename": "components.png",
                "width": ATLAS_SIZE[0],
                "height": ATLAS_SIZE[1],
                "format": "PNG",
                "mode": "RGBA",
                "components": components_manifest,
            },
        ],
        "contrast_summary": {
            "elements_audited": len(all_audits),
            "min_ratio": round(min(e.ratio for e in all_audits), 4),
            "all_pass_4_5": all(e.passes_aa for e in all_audits),
        },
        "contrast_audit": [asdict(entry) for entry in all_audits],
        "credits": credits,
    }

    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8")
    credits_bytes = json.dumps(credits, indent=2, ensure_ascii=False).encode("utf-8")

    zip_bytes = pack_asset_zip((
        ("card.png", card_bytes),
        ("loading.png", loading_bytes),
        ("components.png", atlas_bytes),
        ("manifest.json", manifest_bytes),
        ("credits.json", credits_bytes),
    ))

    return {
        "card_img": card_img,
        "loading_img": loading_img,
        "atlas_img": atlas_img,
        "card_bytes": card_bytes,
        "loading_bytes": loading_bytes,
        "atlas_bytes": atlas_bytes,
        "manifest": manifest,
        "credits": credits,
        "zip_bytes": zip_bytes,
    }
