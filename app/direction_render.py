"""Procedural compositions for SYNAPSE and ELYSIUM."""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Literal

from PIL import Image, ImageChops, ImageDraw, ImageFont

from app.art_directions import ART_DIRECTIONS, ArtDirectionKey, FontSpec, NewDirectionKey
from app.guidance import RenderGuide
from app.render import (
    SCREEN_SIZE, ContrastEntry, FunctionalRoles, draw_procedural_icon, draw_text_binary, get_font,
)

Box = tuple[int, int, int, int]
Tone = Literal["surface", "surface_alt", "primary"]
RenderResult = tuple[Image.Image, list[ContrastEntry], FunctionalRoles]


@lru_cache(maxsize=64)
def _font(spec: FontSpec, size: int, bold: bool) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    face = get_font(size, role=spec[0], bold=bold, family=spec[1])
    if spec[1] in {"cormorant_editorial", "cormorant_italic"} and isinstance(face, ImageFont.FreeTypeFont):
        if face.getname()[0] == "Cormorant Garamond":
            face.set_variation_by_axes([600 if bold else 450])
    return face


def draw_fitted_text(canvas: Image.Image, box: Box, value: str, font_spec: FontSpec,
                     size: int, element: str, fg: tuple[int, int, int], bg: tuple[int, int, int],
                     audit: list[ContrastEntry], *, align: str = "left", bold: bool = True,
                     max_lines: int = 1) -> list[Box]:
    """Fit without truncation and verify the actual backing of each line."""
    draw = ImageDraw.Draw(canvas)
    x0, y0, x1, y1 = box
    for point_size in range(size, 13, -1):
        font = _font(font_spec, point_size, bold)
        lines = [value]
        if max_lines > 1:
            lines = []
            for word in value.split():
                joined = f"{lines[-1]} {word}" if lines else word
                if lines and draw.textlength(joined, font=font) <= x1-x0:
                    lines[-1] = joined
                else:
                    lines.append(word)
                if len(lines) > max_lines:
                    break
        measures = [draw.textbbox((0, 0), row, font=font, anchor="lt") for row in lines]
        gap = max(2, point_size//6)
        height = sum(bottom-top for _, top, _, bottom in measures) + gap*(len(lines)-1)
        if len(lines) <= max_lines and height <= y1-y0 and all(
                right-left <= x1-x0 for left, _, right, _ in measures):
            break
    else:
        raise ValueError(f"Text does not fit: {element}")
    y = (y0+y1-height)//2
    regions = []
    for index, (row, (left, top, right, bottom)) in enumerate(zip(lines, measures)):
        w, h = right-left, bottom-top
        x = {"left": x0, "center": (x0+x1-w)//2, "right": x1-w}[align]
        bounds = x, y, x+w, y+h
        backing = canvas.crop(bounds)
        if backing.mode == "RGBA" and backing.getchannel("A").getextrema() != (255, 255):
            raise ValueError(f"Text has a transparent backing: {element}")
        if ImageChops.difference(backing.convert("RGB"), Image.new("RGB", backing.size, bg)).getbbox():
            raise ValueError(f"Text backing overlaps another element: {element}")
        tag = element if len(lines) == 1 else f"{element}_{index}"
        draw_text_binary(canvas, (x-left, y-top), row, font, fg, bg, tag, audit)
        regions.append(bounds)
        y += h+gap
    return regions


class Frame:
    """A canvas with bounded, verified text and direction-aware decoration."""

    def __init__(self, variant: ArtDirectionKey, roles: FunctionalRoles, size: tuple[int, int],
                 transparent: bool = False, guide: RenderGuide | None = None) -> None:
        self.variant = variant
        self.style = ART_DIRECTIONS[variant]
        self.roles = roles
        self.guide = guide
        self.image = (Image.new("RGBA", size) if transparent else Image.new("RGB", size, roles.surface))
        self.draw = ImageDraw.Draw(self.image)
        self.audit: list[ContrastEntry] = []
        self._text_regions: list[tuple[str, Box, Image.Image]] = []

    def text(self, box: Box, value: str, size: int, element: str, *,
             face: Literal["display", "body", "mono"] = "mono", tone: Tone = "surface",
             align: Literal["left", "center", "right"] = "left", bold: bool = True,
             max_lines: int = 1) -> None:
        font_spec = ("mono", "ibm_plex_mono") if face == "mono" else getattr(self.style, face)
        fg = getattr(self.roles, f"text_on_{tone}")
        bg = getattr(self.roles, tone)
        for bounds in draw_fitted_text(self.image, box, value, font_spec, size, element, fg, bg,
                                       self.audit, align=align, bold=bold, max_lines=max_lines):
            self._text_regions.append((element, bounds, self.image.crop(bounds)))

    def panel(self, box: Box, tone: Tone = "surface_alt", *, width: int = 3) -> None:
        x0, y0, x1, y1 = box
        fill, edge = getattr(self.roles, tone), self.roles.ornament
        if self.variant == "SYNAPSE":
            cut = min(self.style.grid, (y1 - y0) // 4)
            self.draw.polygon([(x0, y0), (x1-cut, y0), (x1, y0+cut), (x1, y1),
                               (x0+cut, y1), (x0, y1-cut)], fill=fill, outline=edge, width=width)
        else:
            self.draw.rounded_rectangle(box, radius=min(self.style.grid, (y1-y0)//2),
                                        fill=fill, outline=edge, width=width)

    def meter(self, box: Box, fraction: float, tone: Tone = "surface_alt") -> None:
        x0, y0, x1, y1 = box
        r = self.roles
        fill = r.ornament if r.primary == getattr(r, tone) else r.primary
        self.draw.rectangle(box, fill=getattr(r, tone), outline=r.ornament, width=2)
        self.draw.rectangle((x0+4, y0+4, x0+4+round((x1-x0-8)*fraction), y1-4), fill=fill)

    def button(self, box: Box, value: str, element: str, *, focused: bool = False) -> None:
        tone = "primary" if focused else "surface_alt"
        self.panel(box, tone)
        x0, y0, x1, y1 = box
        self.text((x0+28, y0+11, x1-28, y1-11), value, 26, element, tone=tone,
                  face="body" if self.variant == "ELYSIUM" else "mono",
                  align="center" if self.variant == "ELYSIUM" else "left")

    def motif(self, box: Box) -> None:
        if self.guide:
            box = self.guide.motif(box)
        if self.variant == "SYNAPSE":
            _neural_core(self.draw, box, self.roles)
        elif self.variant == "ELYSIUM":
            _moon_bloom(self.draw, box, self.roles)
        else:
            x0, y0, x1, y1 = box
            radius = min(x1-x0, y1-y0)//4
            draw_procedural_icon(self.draw, (x0+x1)//2, (y0+y1)//2, radius,
                                 {"NOCTURNE": 3, "ATLAS": 0, "ORBIT": 2}[self.variant], self.variant,
                                 self.roles.primary, self.roles.surface)
        if self.guide:
            x0, y0, x1, y1 = box
            ticks = round(12*self.guide.density)
            reach = max(2, (y1-y0)//24)
            bottom = y0+4*(y1-y0)//5
            for i in range(ticks):
                x = x0+(i+1)*(x1-x0)//(ticks+1)
                self.draw.line((x, bottom-reach, x+round(reach*self.guide.geometry), bottom),
                               fill=self.roles.ornament, width=2)

    def result(self) -> tuple[Image.Image, list[ContrastEntry], FunctionalRoles]:
        for element, bounds, expected in self._text_regions:
            if self.image.crop(bounds).tobytes() != expected.tobytes():
                raise ValueError(f"Text was covered by a later element: {element}")
        return self.image, self.audit, self.roles


def _neural_core(draw: ImageDraw.ImageDraw, box: Box, r: FunctionalRoles) -> None:
    """Clipped, offset layers evoke a fabricated neural relay."""
    x0, y0, x1, y1 = box
    w, h = x1-x0, y1-y0

    def points(coords: list[tuple[int, int]]) -> list[tuple[int, int]]:
        return [(x0 + round(x*w/100), y0 + round(y*h/100)) for x, y in coords]

    line = max(2, w//85)
    draw.polygon(points([(16,47),(46,18),(81,18),(92,30),(92,61),(55,85),(19,85),(10,76)]),
                 fill=r.ornament_alt, outline=r.ornament, width=line)
    draw.polygon(points([(26,42),(54,27),(77,27),(83,36),(75,62),(53,72),(29,72),(21,62)]),
                 fill=r.surface, outline=r.primary, width=line)
    draw.polygon(points([(44,46),(59,37),(72,37),(73,52),(60,62),(42,62)]), fill=r.primary)
    for y, dy in ((28,-16),(40,-9),(73,18),(81,12)):
        draw.line(points([(2,y+dy),(18,y+dy),(34,y),(45,y)]), fill=r.primary, width=line)
        draw.line(points([(72,y),(84,y),(94,y+dy//2),(99,y+dy//2)]), fill=r.ornament, width=line)
    for x in range(40, 73, 8):
        draw.line(points([(x, 89), (x+5, 96)]), fill=r.ornament, width=line)


def _moon_bloom(draw: ImageDraw.ImageDraw, box: Box, r: FunctionalRoles) -> None:
    """A lunar seed framed by mirrored leaf silhouettes and open arcs."""
    x0, y0, x1, y1 = box
    w, h = x1-x0, y1-y0
    cx, cy = (x0+x1)//2, (y0+y1)//2
    radius = min(w, h)*38//100
    stroke = max(2, radius//55)
    for frac, start, end in ((100, 199, 344), (90, 16, 164), (77, 194, 347)):
        s = radius*frac//100
        draw.arc((cx-s, cy-s, cx+s, cy+s), start, end, fill=r.ornament, width=stroke)
    s = radius*38//100
    draw.ellipse((cx-s, cy-s, cx+s, cy+s), fill=r.primary)
    draw.ellipse((cx-s//3, cy-5*s//4, cx+4*s//3, cy+s//2), fill=r.surface)
    draw.ellipse((cx-3, cy+s+11, cx+3, cy+s+17), fill=r.primary)
    for sign in (-1, 1):
        bloom = [(cx + sign * radius * x//100, cy + radius*y//100)
                 for x, y in ((9,88),(43,67),(70,29),(93,-22))]
        draw.line(bloom, fill=r.ornament, width=stroke, joint="curve")
        for i, (x, y) in enumerate(bloom[1:]):
            leaf = radius*(25-i*3)//100
            draw.ellipse((x-leaf//3, y-leaf, x+leaf//3, y+leaf//4), fill=r.ornament_alt)
            draw.ellipse((x-leaf//6, y-leaf//2, x+leaf//6, y+leaf//6), fill=r.ornament)


def _city(frame: Frame) -> None:
    """An elevated district with offset buildings and diagonal power lines."""
    d, r = frame.draw, frame.roles
    if frame.guide and frame.guide.scale != 1:
        # Draw the original city geometry into a fresh region through a coordinate map.
        d = _CityDrawing(d, frame.guide.motif((938, 168, 1850, 925)))
    d.polygon([(950, 722), (1570, 168), (1848, 168), (1848, 834), (1250, 910)],
              fill=r.ornament_alt)
    for index, (x, roof, width) in enumerate(
        ((1042, 505, 106), (1177, 399, 132), (1332, 318, 155),
         (1522, 256, 113), (1672, 398, 122))
    ):
        d.polygon([(x, 838), (x, roof+40), (x+width-30, roof), (x+width, roof+16),
                   (x+width, 826-index*3)], fill=r.surface, outline=r.ornament, width=3)
        spacing = frame.style.grid*2 - (round(18*frame.guide.density) if frame.guide else 0)
        for row in range(roof+85, 801, spacing):
            for col in range(x+18, x+width-24, frame.style.grid):
                length = 13 if (row+col) % 5 else 6
                d.rectangle((col, row, col+length, row+4), fill=r.primary)
    for offset in (0, 17, 38):
        d.line([(938, 835+offset), (1240, 810+offset), (1698, 524+offset), (1850, 517+offset)],
               fill=r.primary, width=5 if offset == 0 else 2)
    d.line([(1095, 925), (1420, 925), (1690, 758), (1848, 758)], fill=r.ornament, width=4)


class _CityDrawing:
    def __init__(self, draw: ImageDraw.ImageDraw, box: Box) -> None:
        self.draw, self.box = draw, box

    def _point(self, point: tuple[int, int]) -> tuple[int, int]:
        x0, y0, x1, y1 = self.box
        x, y = point
        return x0+round((x-938)*(x1-x0)/912), y0+round((y-168)*(y1-y0)/757)

    def polygon(self, points, **options) -> None:
        self.draw.polygon([self._point(point) for point in points], **options)

    def line(self, points, **options) -> None:
        self.draw.line([self._point(point) for point in points], **options)

    def rectangle(self, box, **options) -> None:
        self.draw.rectangle((self._point(box[:2]), self._point(box[2:])), **options)


def render_direction_title(variant: NewDirectionKey, roles: FunctionalRoles,
                           guide: RenderGuide | None = None) -> RenderResult:
    f = Frame(variant, roles, SCREEN_SIZE, guide=guide)
    copy = guide.content if guide else None
    m = f.style.margin
    if variant == "SYNAPSE":
        _city(f)
        f.text((m, 75, 775, 117), (copy and copy.universe_name) or "NEURAL DISTRICT  /  MUNICIPAL NODE 07", 23, "district")
        f.draw.line((m, 144, 686, 144), fill=roles.ornament, width=3)
        f.text((m, 213, 1010, 395), (copy and copy.game_name) or "SYNAPSE", 194, "title",
               face="display", max_lines=2 if copy and copy.game_name else 1)
        f.text((m, 405, 876, 463), (copy and copy.subtitle) or "// NEURAL DISTRICT", 44, "subtitle")
        f.text((m, 485, 817, 528), "A CITY THAT REMEMBERS YOU", 25, "tagline", face="body")
        for i, value in enumerate(("01   ENTER DISTRICT", "02   SIGNAL ARCHIVE", "03   LINK SETTINGS")):
            y = 590 + i*(95 + (round(12*guide.spacing) if guide else 0))
            button = (m+i*24, y, 650+i*24, y+68)
            if guide:
                button = guide.move(button, 80, 30, bounds=(72, 554, 800, 930))
            f.button(button, value, f"menu_{i}", focused=i == 0)
        f.text((m, 967, 1010, 1010), "LINK ONLINE   /   UPLINK 07   /   ACCESS GRANTED", 21, "status")
    else:
        f.text((m, 51, 1920-m, 88), (copy and copy.universe_name) or "A  G A R D E N  O F  M E M O R Y",
               21, "kicker", align="center")
        f.text((m, 101, 1920-m, 248), (copy and copy.game_name) or "Elysium", 176, "title",
               face="display", align="center", max_lines=2 if copy and copy.game_name else 1)
        f.motif((670, 250, 1250, 807))
        f.text((m, 783, 1920-m, 848), (copy and copy.subtitle) or "Beyond the Veil", 60, "subtitle",
               face="body", align="center", bold=False)
        for i, value in enumerate(("Enter the veil", "Remember", "Settings")):
            x = 486+i*326 + ((i-1)*round(22*guide.spacing) if guide else 0)
            button = (x, 888, x+296, 956)
            f.button(guide.move(button, 144, 12) if guide else button, value, f"menu_{i}", focused=i == 0)
        f.text((m, 982, 1920-m, 1023), "A quiet crossing awaits", 30, "hint", face="body",
               align="center", bold=False)
    return f.result()


def _dial(f: Frame, cx: int, cy: int, radius: int, fraction: float) -> None:
    r = f.roles
    box = (cx-radius, cy-radius, cx+radius, cy+radius)
    f.draw.ellipse(box, fill=r.surface, outline=r.ornament, width=2)
    f.draw.arc(box, 270, 270+round(360*fraction), fill=r.primary, width=max(3, radius//9))


def render_direction_hud(variant: NewDirectionKey, roles: FunctionalRoles,
                         guide: RenderGuide | None = None) -> RenderResult:
    f = Frame(variant, roles, SCREEN_SIZE, guide=guide)
    m = f.style.margin
    d = f.draw
    if variant == "SYNAPSE":
        f.panel((m, 72, 591, 316))
        f.text((m+24, 94, 565, 129), "NEURAL UPLINK / 07", 26, "uplink", tone="surface_alt")
        for i, (label, frac) in enumerate((("INTEGRITY   84%", .84), ("ENERGY      68%", .68))):
            y = 152 + i*72
            f.text((m+24, y, 563, y+27), label, 22, f"meter_{i}", tone="surface_alt")
            f.meter((m+24, y+32, 561, y+48), frac)
        f.text((700, 80, 1220, 131), "DISTRICT 07 / EAST VIADUCT", 24, "zone", align="center")
        f.panel((1510, 133, 1848, 395))
        f.text((1536, 154, 1822, 190), "SIGNAL ROUTING", 24, "routing", tone="surface_alt")
        routes = 5 + (round(3*guide.density) if guide else 0)
        for i in range(routes):
            origin = 224+i*76//(routes-1)
            destination = 266+i*52//(routes-1)
            pts = [(1542, origin), (1600+i*19, origin),
                   (1670+i*19, destination), (1815, destination)]
            d.line(pts, fill=roles.primary if i == 1 else roles.ornament, width=3)
        f.text((1536, 341, 1822, 371), "LINK  ACTIVE / 16 MS", 20, "latency", tone="surface_alt")
        f.text((m, 865, 900, 908), "DIAGNOSTIC / TRACE LOST AT NODE 12", 22, "diagnostic")
        for i, value in enumerate(("01 RELAY", "02 FILTER", "03 SPOOL", "04 BYPASS")):
            x = m+i*(236 + (round(14*guide.spacing) if guide else 0))
            dx = max(0, guide.move((0,0,0,0), 90, 0)[0]) if guide else 0
            f.button((x+dx, 931, x+dx+214, 995), value, f"slot_{i}", focused=i == 1)
        f.text((1400, 931, 1848, 995), "CONNECTION  STABLE", 25, "connection", align="right")
        d.line([(1297, 802), (1488, 802), (1596, 867), (1846, 867)], fill=roles.ornament, width=3)
    else:
        f.text((600, 60, 1320, 112), "The garden between", 42, "zone", face="display", align="center")
        d.arc((760, 109, 1160, 185), 10, 170, fill=roles.ornament, width=2)
        f.motif((m, 618, m+253, 880))
        f.motif((1920-m-253, 618, 1920-m, 880))
        f.text((207, 919, 620, 961), "Gather a silver seed", 30, "objective", face="body", bold=False)
        for i, (name, fraction) in enumerate((("Vitality", .84), ("Essence", .68), ("Memory", .52))):
            x = 760+i*200+((i-1)*round(16*guide.spacing) if guide else 0)
            if guide:
                x = guide.move((x,0,x,0), 64, 0)[0]
            _dial(f, x, 882, 53, fraction)
            f.text((x-33, 860, x+33, 903), f"{round(fraction*100)}", 33, f"value_{i}",
                   face="display", align="center")
            f.text((x-85, 948, x+85, 986), name, 30, f"meter_{i}", face="body", align="center")
        f.text((1300, 919, 1713, 961), "Veil · second crossing", 30, "memory", face="body",
               align="right", bold=False)
        d.line((630, 1007, 1290, 1007), fill=roles.ornament, width=2)
    return f.result()


def render_direction_card(
    variant: NewDirectionKey, roles: FunctionalRoles, size: tuple[int, int], guide: RenderGuide | None = None
) -> RenderResult:
    f = Frame(variant, roles, size, transparent=True, guide=guide)
    copy = guide.content if guide else None
    d = f.draw
    if variant == "SYNAPSE":
        d.polygon([(22,22),(432,22),(490,80),(490,730),(80,746),(22,688)],
                  fill=roles.surface, outline=roles.ornament, width=4)
        f.panel((45, 101, 467, 431))
        f.motif((66, 116, 450, 413))
        f.text((48, 44, 435, 81), "NEURAL DISTRICT / HARDWARE", 19, "series")
        f.text((48, 455, 466, 509), (copy and copy.item_name) or "CORTEX RELAY", 44, "item",
               face="display", max_lines=2 if copy and copy.item_name else 1)
        f.text((48, 519, 466, 568) if copy and copy.description else (48, 528, 466, 559),
               (copy and copy.description) or "INTERFACE DEVICE / MK. IV", 21, "class",
               max_lines=2 if copy and copy.description else 1)
        f.panel((48, 583, 466, 670), "primary")
        f.text((67, 598, 447, 653), "CAPACITY  68 / 100", 25, "rating", tone="primary")
        f.text((112, 693, 466, 726), "DISTRICT STOCK / NR-07", 17, "inventory")
    else:
        d.rounded_rectangle((22, 18, 490, 750), radius=61, fill=roles.surface,
                            outline=roles.ornament, width=4)
        d.arc((43, 52, 469, 687), 198, 344, fill=roles.ornament_alt, width=2)
        f.text((70, 125, 442, 155), "RELIQUARY / I", 18, "series", align="center")
        f.motif((54, 171, 458, 542))
        f.text((58, 539, 454, 609), (copy and copy.item_name) or "Silver Seed", 55, "item",
               face="display", align="center", max_lines=2 if copy and copy.item_name else 1)
        f.text((58, 610, 454, 661) if copy and copy.description else (58, 614, 454, 651),
               (copy and copy.description) or "A bloom held in memory", 28, "class", face="body",
               align="center", bold=False, max_lines=2 if copy and copy.description else 1)
        d.line((167, 668, 345, 668), fill=roles.ornament, width=2)
        f.text((75, 689, 437, 727), "ESSENCE  /  12", 19, "rating", align="center")
    return f.result()


def render_direction_loading(variant: NewDirectionKey, roles: FunctionalRoles,
                             guide: RenderGuide | None = None) -> RenderResult:
    f = Frame(variant, roles, SCREEN_SIZE, guide=guide)
    copy = guide.content if guide else None
    d = f.draw
    if variant == "SYNAPSE":
        f.text((72, 79, 930, 140), (copy and (copy.universe_name or copy.game_name)) or "SYNAPSE // NEURAL DISTRICT", 36, "universe")
        f.text((72, 223, 1230, 356), "SYNCHRONIZING", 113, "headline", face="display")
        f.text((72, 391, 976, 457), (copy and copy.subtitle) or "RECONSTRUCTING THE DISTRICT SIGNAL", 28, "status")
        f.panel((72, 587, 1164, 830))
        f.text((106, 614, 1119, 660), "DATA SECTORS // SEQUENCE 07", 31, "sequence", tone="surface_alt")
        for i in range(25):
            x = 108 + 40*i
            d.rectangle((x, 698, x+30, 748), fill=roles.primary if i < 18 else roles.ornament_alt)
        f.text((106, 760, 1119, 806), "SYNC PREVIEW   72%", 24, "progress", tone="surface_alt")
        f.motif((1217, 224, 1841, 805))
        d.line([(72, 916), (1128, 916), (1190, 871), (1846, 871)], fill=roles.ornament, width=3)
        f.text((72, 940, 1020, 992), "NODE 07 / HANDSHAKE ESTABLISHED", 23, "footer")
    else:
        f.text((88, 77, 1832, 124), (copy and (copy.universe_name or copy.game_name)) or "ELYSIUM — BEYOND THE VEIL",
               23, "universe", align="center")
        f.motif((641, 102, 1279, 672))
        f.text((88, 651, 1832, 754), "Through the veil", 96, "headline", face="display", align="center")
        f.text((88, 768, 1832, 824), (copy and copy.subtitle) or "The garden is remembering", 41, "status",
               face="body", align="center", bold=False)
        f.meter((688, 862, 1232, 880), .72, "surface")
        f.text((88, 906, 1832, 952), "CROSSING PREVIEW  /  72%", 22, "progress", align="center")
    return f.result()


def render_direction_atlas(
    variant: NewDirectionKey, roles: FunctionalRoles, size: tuple[int, int], guide: RenderGuide | None = None
) -> tuple[Image.Image, list[ContrastEntry], FunctionalRoles, list[dict[str, Any]]]:
    f = Frame(variant, roles, size, transparent=True, guide=guide)
    urban = variant == "SYNAPSE"
    # All registered regions are half-open and include clear padding around their ink.
    entries: list[tuple[str, str, Box]] = [
        ("button_normal", "button", (28, 30, 485, 111) if urban else (125, 30, 471, 117)),
        ("button_focused", "button", (533, 50, 994, 131) if urban else (553, 30, 899, 117)),
        ("panel_primary", "panel", (28, 163, 495, 459) if urban else (161, 147, 863, 443)),
        ("stat_bar_primary", "bar", (533, 167, 994, 260) if urban else (45, 485, 490, 582)),
        ("stat_bar_secondary", "bar", (574, 283, 994, 376) if urban else (534, 485, 979, 582)),
        ("badge_pill", "badge", (599, 403, 994, 482) if urban else (358, 614, 666, 696)),
    ]
    for name, kind, box in entries:
        x0, y0, x1, y1 = box
        inside = (x0+3, y0+3, x1-4, y1-4)
        if kind == "button":
            f.button(inside, "ENTER DISTRICT" if urban else "Enter the veil", name,
                     focused=name == "button_focused")
            continue
        f.panel(inside)
        if kind == "panel":
            f.text((x0+32, y0+20, x1-32, y0+66), "SIGNAL RELAY" if urban else "Memory garden",
                   31, name, tone="surface_alt", face="display", align="left" if urban else "center")
            f.motif((x0+82, y0+72, x1-82, y1-24))
        elif kind == "bar":
            first = name == "stat_bar_primary"
            value = ("INTEGRITY" if first else "ENERGY") if urban else ("Vitality" if first else "Essence")
            f.text((x0+28, y0+14, x1-28, y0+47), value, 23, name, tone="surface_alt",
                   align="left" if urban else "center")
            f.meter((x0+32, y0+56, x1-32, y0+73), .84 if first else .68)
        else:
            f.text((x0+24,y0+14,x1-24,y1-14), "LINK ONLINE" if urban else "Memory kept",
                   25, name, tone="surface_alt", align="center")

    y = 556 if urban else 774
    dx, dy = guide.move((0,0,0,0), 18, 22)[:2] if guide else (0, 0)
    y += dy
    for i, label in enumerate(("relay", "filter", "spool", "bypass") if urban else ("seed", "moon", "bloom", "veil")):
        x = 44 + i * 240 + dx
        box = (x, y, x+210, y+197)
        entries.append((f"icon_{label}", "icon", box))
        f.panel((x+3, y+3, x+206, y+193), "surface")
        if i == 0:
            f.motif((x+20, y+12, x+190, y+139))
        elif urban:
            for k in range(3):
                f.draw.line([(x+36,y+61+k*18),(x+82+k*11,y+61+k*18),
                             (x+108+k*11,y+32+k*10),(x+171,y+32+k*10)],
                            fill=roles.primary if k == i-1 else roles.ornament, width=4+i)
        else:
            _dial(f, x+105, y+76, 43, i*.24)
            f.draw.ellipse((x+95-i*2,y+66-i*2,x+115+i*2,y+86+i*2), fill=roles.ornament_alt)
        f.text((x+20, y+145, x+190, y+181), label.upper() if urban else label.title(),
               22, f"icon_{label}", align="center")
    manifest = [
        {"name": name, "kind": kind, "x": x0, "y": y0, "width": x1-x0, "height": y1-y0}
        for name, kind, (x0, y0, x1, y1) in entries
    ]
    return (*f.result(), manifest)
