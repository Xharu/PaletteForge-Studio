"""Editorial layouts for the two new art directions at both poster sizes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from PIL import Image

from app.art_directions import NewDirectionKey
from app.direction_render import Box, Frame
from app.print_poster import PRINT_SIZE, _format_year, _paste_fitted_artwork
from app.render import ContrastEntry, FunctionalRoles, _rgb_tuple


@dataclass(frozen=True)
class PosterLayout:
    heading: Box
    subtitle: Box
    artwork: Box
    ornament: Box
    metadata_y: int
    strip_y: int
    swatches_y: int


# Co-ordinates use a 1240 × 1754 design grid. A4 scales the grid by two.
_LAYOUTS = {
    ("SYNAPSE", False): PosterLayout((72, 111, 1060, 231), (74, 247, 1080, 302),
        (72, 337, 1168, 1067), (923, 1105, 1172, 1343), 1120, 1380, 1437),
    ("SYNAPSE", True): PosterLayout((64, 127, 1100, 249), (66, 261, 950, 314),
        (64, 359, 902, 1194), (946, 392, 1168, 616), 1245, 1476, 672),
    ("ELYSIUM", False): PosterLayout((90, 142, 1150, 265), (90, 274, 1150, 329),
        (151, 376, 1089, 1051), (497, 44, 743, 150), 1104, 1350, 1422),
    ("ELYSIUM", True): PosterLayout((84, 1050, 1156, 1170), (84, 1175, 1156, 1236),
        (108, 178, 1132, 950), (525, 944, 715, 1052), 1265, 1479, 1530),
}


def _editorial_roles(variant: NewDirectionKey, palette: list[dict[str, Any]]) -> FunctionalRoles:
    colors = [_rgb_tuple(item["rgb"]) for item in palette]
    if variant == "SYNAPSE":
        surface, alternate, ink = (20, 20, 24), (34, 34, 40), (245, 238, 226)
        ornament, secondary = colors[2], colors[3]
    else:
        surface, alternate, ink = (244, 240, 225), (229, 224, 211), (36, 39, 43)
        ornament, secondary = colors[-2], colors[2]
    return FunctionalRoles(
        surface=surface, surface_alt=alternate, primary=ornament,
        ornament=ornament, ornament_alt=secondary, text_on_surface=ink,
        text_muted_on_surface=ink, text_on_surface_alt=ink, text_on_primary=ink, hex_map={},
    )


def render_direction_poster(
    artwork: dict[str, Any], palette_entry: dict[str, Any], artwork_image: Image.Image,
    variant: NewDirectionKey, size: tuple[int, int]
) -> tuple[Image.Image, list[ContrastEntry]]:
    """Keep the source art uncropped and the color samples exact."""
    large = size == PRINT_SIZE
    scale = 2 if large else 1
    urban = variant == "SYNAPSE"
    align = "left" if urban else "center"
    palette = palette_entry["palette"]
    roles = _editorial_roles(variant, palette)
    layout = _LAYOUTS[variant, large]
    frame = Frame(variant, roles, size)
    draw = frame.draw

    def box(value: Box) -> Box:
        x0, y0, x1, y1 = value
        return x0*scale, y0*scale, x1*scale, y1*scale

    def line(value: Box, width: int = 2) -> None:
        draw.line(box(value), fill=roles.ornament, width=width*scale)

    if urban:
        line((64, 92, 753, 92), 3)
        for i in range(7):
            x = 890+i*36
            draw.polygon([(x*scale, 71*scale), ((x+20)*scale, 71*scale),
                          ((x+30)*scale, 86*scale), ((x+11)*scale, 86*scale)],
                         fill=roles.ornament_alt if i % 2 else roles.ornament)
        line((34, 360, 34, 845))
        line((34, 875, 34, 1112), 4)
    else:
        draw.rounded_rectangle(box((60, 38, 1180, 1720)), radius=175*scale,
                               outline=roles.ornament, width=2*scale)
        for x in (93, 1147):
            line((x, 640, x, 946))

    frame.text(box(layout.heading), "SYNAPSE" if urban else "Elysium", 125*scale,
               "direction", face="display", align=align)
    frame.text(box(layout.subtitle), "// NEURAL DISTRICT" if urban else "Beyond the Veil",
               40*scale, "subtitle", face="body", align=align)
    matrix = box(layout.artwork)
    draw.rectangle(matrix, fill=roles.surface_alt, outline=roles.ornament, width=3*scale)
    _paste_fitted_artwork(frame.image, artwork_image, matrix, 22*scale)
    frame.motif(box(layout.ornament))

    meta_y = layout.metadata_y
    right = 899 if urban and not large else 1160
    metadata = [
        (str(artwork.get("title") or "Untitled"), 43, "artwork", "display"),
        (f"{artwork.get('artist') or 'Unknown'} · {_format_year(artwork)}", 23, "artist", "body"),
        (f"CMA {artwork['id']}  /  ACCESSION {artwork['accession_number']}", 19, "accession", "mono"),
    ]
    for (value, points, name, face), (dy, height) in zip(metadata, ((0,70), (74,40), (118,35))):
        frame.text(box((83, meta_y+dy, right, meta_y+dy+height)), value, points*scale,
                   name, face=face, align=align)

    cursor = 88
    cumulative = 0.0
    for i, item in enumerate(palette):
        cumulative += item["share"]
        x_next = 1152 if i == len(palette)-1 else 88+round(1064*cumulative)
        if x_next > cursor:
            draw.rectangle((cursor*scale, layout.strip_y*scale, x_next*scale-1,
                            (layout.strip_y+14)*scale), fill=_rgb_tuple(item["rgb"]))
        cursor = x_next
        y = layout.swatches_y
        if urban and large:
            x, y = 937, y+i*95
        else:
            x = 94+i*216
        rgb = _rgb_tuple(item["rgb"])
        if urban:
            draw.rectangle(box((x, y, x+35, y+29)), fill=rgb, outline=roles.ornament, width=scale)
        else:
            draw.ellipse(box((x+10, y+7, x+36, y+33)), fill=rgb, outline=roles.ornament, width=scale)
        frame.text(box((x+48, y, x+182, y+28)), item["hex"], 19*scale, f"swatch_{i}")
        frame.text(box((x+48, y+29, x+182, y+54)), f"{item['share']:.2%}", 17*scale, f"share_{i}")
        role_names = [role.upper() for role, color in palette_entry["roles"].items() if color == item["hex"]]
        frame.text(box((x+48, y+55, x+182, y+80)), " / ".join(role_names) or "SUPPORT",
                   14*scale, f"role_{i}", bold=False)

    line((88, 1642, 1152, 1642))
    license_name = artwork.get("share_license_status") or artwork.get("license") or "CC0"
    frame.text(box((90, 1658, 1150, 1690)), f"Cleveland Museum of Art Open Access  /  {license_name}",
               18*scale, "credit", align=align)
    frame.text(box((90, 1696, 1150, 1720)),
               "PALETTE FORGE STUDIO  /  A4 EDITION · 300 DPI" if large else "PALETTE FORGE STUDIO  /  CHROMATIC EDITION",
               15*scale, "edition", align=align)
    image, audit, _ = frame.result()
    return image, audit
