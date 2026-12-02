"""Palette-safe editorial layouts for the guided catalogue and reference paths."""

from __future__ import annotations

from PIL import Image, ImageOps

from app.direction_render import Frame
from app.generation_context import GenerationContext
from app.print_poster import PRINT_SIZE
from app.render import ContrastEntry, FunctionalRoles


def _mounted_palette_art(frame: Frame, image: Image.Image, box: tuple[int, int, int, int],
                         context: GenerationContext) -> None:
    """Place an explicitly authorized raster, with no colors outside the five swatches."""
    x0, y0, x1, y1 = box
    limit = (x1-x0-12, y1-y0-12)
    colors = [channel for swatch in context.swatches for channel in swatch.rgb]
    # Decode already normalizes to RGB or RGBA. Resize in that mode to
    # avoid a full-size RGBA copy, then flatten only the transparent plate.
    with ImageOps.contain(image, limit, Image.Resampling.LANCZOS) as shown, Image.new("P", (1, 1)) as lookup:
        lookup.putpalette(colors + colors[-3:] * 251)
        if shown.mode == "RGBA":
            with Image.new("RGB", shown.size, frame.roles.surface) as backdrop, shown.getchannel("A") as mask:
                backdrop.paste(shown, mask=mask)
                indexed = backdrop.quantize(palette=lookup, dither=Image.Dither.NONE)
        else:
            indexed = shown.quantize(palette=lookup, dither=Image.Dither.NONE)
        with indexed, indexed.convert("RGB") as mapped:
            frame.image.paste(mapped, ((x0+x1-mapped.width)//2, (y0+y1-mapped.height)//2))


def render_guided_poster(context: GenerationContext, roles: FunctionalRoles, size: tuple[int, int],
                         original: Image.Image | None) -> tuple[Image.Image, list[ContrastEntry]]:
    scale = 2 if size == PRINT_SIZE else 1
    # Layout windows share the same base grid, with distinct placement by artistic direction.
    layout = {
        "NOCTURNE": ((218, 342, 1022, 1142), "center", 130),
        "ATLAS": ((105, 342, 1147, 1107), "left", 162),
        "ORBIT": ((133, 342, 1107, 1115), "left", 134),
        "SYNAPSE": ((145, 342, 1134, 1127), "left", 135),
        "ELYSIUM": ((200, 346, 1040, 1120), "center", 144),
    }
    window, alignment, headline_y = layout[context.theme]
    if scale == 2:
        # A4 uses a tall plate and a taller separation above the palette.
        window = (window[0]+32, window[1]-10, window[2]-32, window[3]+28)
    frame = Frame(context.theme, roles, size, guide=context.guide)
    content = context.settings.content
    margin = 88 + round(20*context.guide.margin)

    def rect(value: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
        return tuple(edge*scale for edge in value)

    def row(y: int, height: int, value: str, points: int, label: str, *,
            face: str = "mono", lines: int = 1) -> None:
        frame.text(rect((margin, y, 1240-margin, y+height)), value, points*scale, label,
                   face=face, align=alignment, max_lines=lines)

    title = content.poster_title or content.game_name or frame.style.universe
    row(72, 36, content.project_name or "PALETTE FORGE STUDIO", 19, "project")
    row(headline_y, 124, title, 87, "poster_heading", face="display", lines=2)
    if content.subtitle:
        row(288, 38, content.subtitle, 23, "poster_subtitle", face="body")

    mounted = context.guide.move(window, 48, 35, bounds=(86, 329, 1154, 1170))
    box = rect(mounted)
    frame.panel(box, "surface_alt", width=4*scale)
    x0, y0, x1, y1 = mounted
    interior = rect((x0+30, y0+30, x1-30, y1-30))
    if original is None:
        frame.motif(interior)
    else:
        _mounted_palette_art(frame, original, interior, context)

    y = 1183
    caption = ("Referencia del usuario" if context.cma_id is None
               else f"CMA {context.cma_id}  /  ACC. {context.credits['accession_number']}")
    row(y, 36, caption, 20, "provenance")
    if context.credits.get("title"):
        row(y+43, 51, str(context.credits["title"]), 32, "source_title", face="display", lines=2)
    if context.credits.get("artist"):
        row(y+102, 43, str(context.credits["artist"]), 24, "source_artist", face="body", lines=2)
    if original is not None:
        row(1334, 28, "Imagen autorizada · interpretada en cinco colores", 17, "image_treatment")

    cumulative = 0.0
    x = margin*scale
    width = (1240-2*margin)*scale
    for index, swatch in enumerate(context.swatches):
        cumulative += swatch.share
        end = margin*scale + (width if index == 4 else round(width*cumulative))
        if end > x:
            frame.draw.rectangle((x, 1390*scale, end-1, 1421*scale), fill=swatch.rgb)
        x = end
        x0 = margin + (1240-2*margin)*index//5
        x1 = margin + (1240-2*margin)*(index+1)//5
        frame.text(rect((x0, 1446, x1, 1487)), swatch.hex, 20*scale, f"swatch_{index}", align="center")
        frame.text(rect((x0, 1494, x1, 1530)), f"{swatch.share:.2%}", 16*scale, f"share_{index}", align="center")
    row(1580, 44, "Cleveland Museum of Art Open Access  /  CC0" if context.cma_id
        else "Referencia aportada por el usuario", 19, "credit")
    row(1652, 40, "A4  /  300 DPI" if scale == 2 else "EDICIÓN CROMÁTICA", 18, "edition")
    image, audit, _ = frame.result()
    return image, audit
