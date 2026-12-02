"""Draw guided screen layouts with the existing direction motifs and text audit."""

from app.composition import Composition
from app.art_directions import ArtDirectionKey
from app.direction_render import Frame, _city, _dial
from app.guidance import Box, RenderGuide
from app.render import (
    SCREEN_SIZE, FunctionalRoles, ScreenKind, _draw_pointed_arch, _variant_copy,
    draw_background_ornament, draw_procedural_icon,
)
from PIL import Image, ImageDraw

_COPY = {
    "SYNAPSE": {
        "game_title": "SYNAPSE", "subtitle": "NEURAL DISTRICT", "hint": "MUNICIPAL UPLINK / NODE 07",
        "buttons": ["ENTER DISTRICT", "SIGNAL ARCHIVE", "LINK SETTINGS"],
        "status_title": "NEURAL UPLINK", "bar_1": ("INTEGRITY", "84"), "bar_2": ("ENERGY", "68"),
        "minimap_title": "SIGNAL ROUTING", "zone": "EAST VIADUCT",
        "objective": "TRACE THE SIGNAL", "slots": ["RELAY", "FILTER", "SPOOL", "BYPASS"],
    },
    "ELYSIUM": {
        "game_title": "Elysium", "subtitle": "Beyond the Veil", "hint": "A GARDEN OF MEMORY",
        "buttons": ["Enter the veil", "Remember", "Settings"],
        "status_title": "The garden between", "bar_1": ("Vitality", "84"), "bar_2": ("Essence", "68"),
        "minimap_title": "Lunar crossing", "zone": "Second crossing",
        "objective": "Gather a silver seed", "slots": ["Seed", "Veil", "Memory", "Path"],
    },
}


def _controls(box: Box, arrangement: str, count: int, spacing: float) -> list[Box]:
    x, y, right, bottom = box
    w, h = right-x, bottom-y
    gap = 14 + round(14*spacing)
    if arrangement == "stack":
        ht = min(80, (h-gap*(count-1))//count)
        y += (h-count*ht-gap*(count-1))//2
        return [(x, y+i*(ht+gap), right, y+i*(ht+gap)+ht) for i in range(count)]
    if arrangement == "steps":
        step = min(64, w//9)
        ht = min(72, (h-gap*(count-1))//count)
        y += (h-count*ht-gap*(count-1))//2
        return [(x+i*step, y+i*(ht+gap), right-(count-1-i)*step, y+i*(ht+gap)+ht) for i in range(count)]
    if arrangement == "grid":
        width = (w-gap)//2
        y += (h-160-gap)//2
        return [(x, y, x+width, y+80), (x+width+gap, y, right, y+80), (x, y+80+gap, right, y+160+gap)]
    width = (w-gap*(count-1))//count
    y += (h-68)//2
    return [(x+i*(width+gap), y, x+i*(width+gap)+width, y+68) for i in range(count)]


def _illustration(frame: Frame, box: Box, composition: Composition) -> None:
    theme = frame.variant
    guide = frame.guide
    assert guide is not None
    x0, y0, x1, y1 = guide.motif(box)
    if theme in ("NOCTURNE", "ATLAS", "ORBIT", "SYNAPSE"):
        if theme == "SYNAPSE":
            original = Frame(theme, frame.roles, SCREEN_SIZE)
            with original.image:
                _city(original)
                with original.image.crop((930, 140, 1880, 965)) as skyline:
                    _paste_illustration(frame, skyline, (x0, y0, x1, y1))
        else:
            with Image.new("RGB", SCREEN_SIZE, frame.roles.surface) as source:
                draw_background_ornament(ImageDraw.Draw(source), *SCREEN_SIZE, theme, frame.roles, mode="title")
                if theme == "ORBIT":
                    with source.crop((870, 72, 1890, 1008)) as planet:
                        _paste_illustration(frame, planet, (x0, y0, x1, y1))
                else:
                    _paste_illustration(frame, source, (x0, y0, x1, y1))
    else:
        frame.motif(box)
    if theme != "ELYSIUM":
        ticks = round(10*guide.density)
        for index in range(ticks):
            x = x0+18+(index+1)*(x1-x0-36)//(ticks+1)
            frame.draw.line((x, y1-8, x+6+round(12*guide.geometry), y1-13),
                            fill=frame.roles.ornament, width=2)
    if composition.strategy.trajectory:
        start, end = (y1-34, y0+34) if composition.ascending else (y0+34, y1-34)
        points = [(x0+20, start), (x0+(x1-x0)//2, (start+end)//2), (x1-20, end)]
        frame.draw.line(points, fill=frame.roles.ornament, width=3)
        for x, y in points:
            frame.draw.rectangle((x-5, y-5, x+5, y+5), fill=frame.roles.primary)


def _paste_illustration(frame: Frame, source: Image.Image, box: Box) -> None:
    x0, y0, x1, y1 = box
    factor = min((x1-x0)/source.width, (y1-y0)/source.height)
    with source.resize((round(source.width*factor), round(source.height*factor)), Image.Resampling.NEAREST) as motif:
        frame.image.paste(motif, ((x0+x1-motif.width)//2, (y0+y1-motif.height)//2))


def _title(frame: Frame, layout: dict[str, Box], composition: Composition, copy: dict) -> None:
    guide = frame.guide
    assert guide is not None
    x, y, right, bottom = layout["heading"]
    align = composition.strategy.align
    if align == "left" and composition.mirrored:
        align = "right"
    frame.text((x, y, right, y+38), guide.content.universe_name or copy["hint"], 23, "eyebrow", align=align)
    frame.text((x, y+50, right, bottom-67), guide.content.game_name or copy["game_title"], 118, "title",
               face="display", align=align, max_lines=2 if guide.content.game_name else 1)
    frame.text((x, bottom-54, right, bottom), guide.content.subtitle or copy["subtitle"], 42, "subtitle",
               face="body", align=align, max_lines=2)
    _illustration(frame, layout["motif"], composition)
    for index, (box, text) in enumerate(zip(_controls(layout["controls"], composition.strategy.controls, 3,
                                                      guide.spacing), copy["buttons"])):
        frame.button(box, text, f"menu_{index}", focused=index == 0)


def _telemetry(frame: Frame, box: Box) -> None:
    x, y, right, bottom = box
    cx, cy = (x+right)//2, (y+bottom)//2
    guide = frame.guide
    assert guide is not None
    radius = round((bottom-y-12) * (.36 + .11*guide.scale))
    ink, accent = frame.roles.ornament, frame.roles.primary
    if frame.variant in ("ORBIT", "ATLAS"):
        for index in range(1, 4):
            rad = radius*index//3
            rx = rad * (2 if frame.variant == "ATLAS" else 1)
            frame.draw.ellipse((cx-rx, cy-rad, cx+rx, cy+rad), outline=ink, width=2)
        frame.draw.line((cx-radius, cy+radius//2, cx+radius, cy-radius//2), fill=accent, width=2)
    elif frame.variant == "NOCTURNE":
        for height in (radius, radius*2):
            _draw_pointed_arch(frame.draw, cx, cy+radius, height//3, height, outline=ink, width=2)
    elif frame.variant == "SYNAPSE":
        lines = 4 + round(4*guide.density)
        for i in range(lines):
            row = y + (i+1)*(bottom-y)//(lines+1)
            frame.draw.line((x+14, row, cx-30+i*6, row, cx+40+i*6, row-12, right-12, row-12),
                            fill=accent if i == 1 else ink, width=2)
    else:
        frame.motif(box)


def _hud(frame: Frame, layout: dict[str, Box], copy: dict) -> None:
    if frame.variant == "ORBIT":
        # Deliberate bottom bleed. The play area remains clear and the limb
        # intersects the canvas edge instead of ending at a pasted seam.
        frame.draw.ellipse((265, 1018, 1655, 1280), fill=frame.roles.surface_alt, outline=frame.roles.ornament, width=2)
    x, y, right, bottom = layout["status"]
    frame.panel(layout["status"])
    frame.text((x+26, y+13, right-26, y+48), copy["status_title"], 31, "status", tone="surface_alt", face="display")
    for i, (label, value) in enumerate((copy["bar_1"], copy["bar_2"])):
        fraction = (.84, .68)[i]
        if frame.variant == "ELYSIUM":
            cx = x+(1+2*i)*(right-x)//4
            _dial(frame, cx, y+106, 33, fraction)
            frame.text((cx-85, y+148, cx+85, y+181), f"{label}  {value}", 24, f"meter_{i}",
                       tone="surface_alt", face="body", align="center")
        else:
            top = y+57+66*i
            frame.text((x+26, top, right-26, top+29), f"{label}  {value}", 23, f"meter_{i}", tone="surface_alt")
            frame.meter((x+26, top+33, right-26, top+53), fraction)
    x, y, right, bottom = layout["telemetry"]
    frame.panel(layout["telemetry"])
    frame.text((x+29, y+14, right-29, y+54), copy["minimap_title"], 24, "telemetry", tone="surface_alt")
    guide = frame.guide
    assert guide is not None
    telemetry = guide.move((x+49, y+72, right-49, bottom-24), 29, 19,
                           bounds=(x+32, y+59, right-32, bottom-12))
    _telemetry(frame, telemetry)
    x, y, right, bottom = layout["objective"]
    frame.panel(layout["objective"])
    frame.text((x+24, y+17, right-24, y+57), copy["zone"], 23, "zone", tone="surface_alt")
    frame.text((x+24, y+68, right-24, bottom-20), copy["objective"], 33, "objective",
               tone="surface_alt", face="body", max_lines=2)
    x, y, right, bottom = layout["controls"]
    tone = frame.roles
    frame.panel(layout["controls"])
    for i, text in enumerate(copy["slots"]):
        width = (right-x-40)//4
        left = x+20+i*width
        center = left+width//2
        draw_procedural_icon(frame.draw, center, y+65, 19, i, frame.variant, tone.primary, tone.surface_alt)
        frame.text((left+3, y+112, left+width-3, bottom-12), text, 20, f"slot_{i}", tone="surface_alt", align="center")


def render_adaptive_screen(theme: ArtDirectionKey, roles: FunctionalRoles, guide: RenderGuide,
                           composition: Composition, kind: ScreenKind):
    frame = Frame(theme, roles, SCREEN_SIZE, guide=guide)
    copy = _COPY[theme] if theme in _COPY else _variant_copy(theme, {})
    layout = composition.regions(kind)
    if kind == "title":
        _title(frame, layout, composition, copy)
    else:
        _hud(frame, layout, copy)
    return frame.result()
