"""Validated creative options and deterministic, bounded layout controls."""

from __future__ import annotations

import hashlib
import math
import random
import unicodedata
from dataclasses import dataclass, field, fields
from typing import Literal

from app.art_directions import ART_DIRECTIONS, ArtDirectionKey
from app.config import RANDOM_SEED

AnalysisLevel = Literal["palette", "style", "composition"]
Box = tuple[int, int, int, int]
ENGINE_VERSION = "10E.4.2/1"
VARIATION_SALT = "10E.3/1"
CONTENT_LIMITS = {
    "game_name": 40, "subtitle": 64, "universe_name": 36, "item_name": 30,
    "description": 72, "poster_title": 52, "project_name": 36,
}


def plain_text(value: str | None, field_name: str, limit: int) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{field_name} debe ser texto")
    value = unicodedata.normalize("NFC", value)
    allowed = " .,¡!¿?()-–—'’&"
    if any(not (c in allowed or (c.isascii() and c.isdigit())
                or (c.isalpha() and unicodedata.name(c, "").startswith("LATIN "))) for c in value):
        raise ValueError(f"{field_name} contiene caracteres no admitidos")
    value = " ".join(value.split())
    if not value or len(value) > limit or value in {".", ".."}:
        raise ValueError(f"{field_name} debe contener entre 1 y {limit} caracteres")
    return value


@dataclass(frozen=True)
class CreativeContent:
    game_name: str | None = None
    subtitle: str | None = None
    universe_name: str | None = None
    item_name: str | None = None
    description: str | None = None
    poster_title: str | None = None
    project_name: str | None = None

    def __post_init__(self) -> None:
        for entry in fields(self):
            name = entry.name
            object.__setattr__(self, name, plain_text(getattr(self, name), name, CONTENT_LIMITS[name]))


@dataclass(frozen=True)
class CreativeSettings:
    theme: ArtDirectionKey | Literal["AUTO"] = "AUTO"
    mode: Literal["strict", "flexible"] = "strict"
    level: AnalysisLevel = "palette"
    influence: float = 0
    seed: int = RANDOM_SEED
    variation: bool = False
    content: CreativeContent = field(default_factory=CreativeContent)

    def __post_init__(self) -> None:
        if not isinstance(self.theme, str) or (self.theme != "AUTO" and self.theme not in ART_DIRECTIONS):
            raise ValueError("Dirección artística desconocida")
        if self.mode not in ("strict", "flexible") or self.level not in ("palette", "style", "composition"):
            raise ValueError("Modo cromático o nivel de análisis incorrecto")
        if type(self.influence) not in (float, int) or not 0 <= self.influence <= 100 or not math.isfinite(self.influence):
            raise ValueError("La influencia debe estar entre 0 y 100")
        if type(self.seed) is not int or not 0 <= self.seed < 2**32:
            raise ValueError("La semilla debe ser un entero entre 0 y 2³²−1")
        if type(self.variation) is not bool or not isinstance(self.content, CreativeContent):
            raise ValueError("Variación o contenido incorrecto")


@dataclass(frozen=True)
class VisualSignals:
    available: bool = False
    luma: float = .5
    contrast: float = .5
    density: float = .5
    complexity: float = .5
    symmetry: float = .5
    axial: float = .5
    openness: float = .5
    horizontal: float = .5
    focal_x: float = .5
    focal_y: float = .5
    balance: float = .5
    regularity: float = 0
    diagonal: float = 0
    organic: float = 0
    horizontal_edges: float = 0
    vertical_edges: float = 0
    mass_x: float | None = None
    mass_y: float | None = None


@dataclass(frozen=True)
class RenderGuide:
    content: CreativeContent
    style_strength: float
    composition_strength: float
    density: float
    geometry: float
    spacing: float
    scale: float
    horizontal_bias: float
    vertical_bias: float
    margin: float
    variation_x: float
    variation_y: float

    def move(self, box: Box, x_budget: int, y_budget: int, *, bounds: Box | None = None) -> Box:
        x0, y0, x1, y1 = box
        dx = round(x_budget * max(-1.0, min(1.0, self.horizontal_bias + self.variation_x)))
        dy = round(y_budget * max(-1.0, min(1.0, self.vertical_bias + self.variation_y)))
        if bounds:
            dx = max(bounds[0]-x0, min(bounds[2]-x1, dx))
            dy = max(bounds[1]-y0, min(bounds[3]-y1, dy))
        return x0+dx, y0+dy, x1+dx, y1+dy

    def motif(self, box: Box) -> Box:
        """Shrink and reposition a motif inside its fixed safe window."""
        x0, y0, x1, y1 = box
        px = round((x1-x0) * (1-self.scale) / 2)
        py = round((y1-y0) * (1-self.scale) / 2)
        shifted = self.move((x0+px, y0+py, x1-px, y1-py), px, py)
        return shifted


def make_guide(settings: CreativeSettings, signals: VisualSignals, theme: ArtDirectionKey,
               fingerprint: str) -> RenderGuide:
    strength = settings.influence / 100 if settings.level != "palette" and signals.available else 0
    space = strength if settings.level == "composition" else 0
    density = strength * (.60*signals.density + .30*signals.complexity + .10*signals.regularity)
    spacing = strength * (.58*(1-signals.complexity) + .32*(1-signals.density) + .10*(1-signals.regularity))
    variation_x = variation_y = scatter = 0.0
    if settings.variation:
        material = f"{VARIATION_SALT}|{settings.seed}|{theme}|{fingerprint}".encode()
        rng = random.Random(int.from_bytes(hashlib.sha256(material).digest(), "big"))
        variation_x, variation_y = (rng.uniform(-.45, .45) for _ in range(2))
        scatter = rng.uniform(.035, .11)
    focal_x = signals.focal_x if signals.mass_x is None else .35*signals.focal_x + .65*signals.mass_x
    focal_y = signals.focal_y if signals.mass_y is None else .35*signals.focal_y + .65*signals.mass_y
    return RenderGuide(
        settings.content, strength, space, density, strength * max(signals.axial, signals.diagonal), spacing,
        1 - .16*spacing - .13*density - .08*strength*abs(signals.luma-.5) - .09*space*signals.openness - scatter,
        space * (1.5*(focal_x-.5) + .5*(signals.balance-.5)),
        space * 2*(focal_y-.5), space * (.2 + .8*signals.openness),
        variation_x, variation_y,
    )
