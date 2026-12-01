"""Internal art directions, independent of artwork and palette."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

StyleVariant = Literal["NOCTURNE", "ATLAS", "ORBIT"]
ArtDirectionKey = Literal["NOCTURNE", "ATLAS", "ORBIT", "SYNAPSE", "ELYSIUM"]
NewDirectionKey = Literal["SYNAPSE", "ELYSIUM"]
FontRole = Literal["sans", "serif", "mono"]
FontSpec = tuple[FontRole, str]


@dataclass(frozen=True)
class ArtDirection:
    universe: str
    genre: str
    composition: str
    motif: str
    display: FontSpec
    body: FontSpec
    margin: int
    grid: int


ART_DIRECTIONS = MappingProxyType({
    "NOCTURNE": ArtDirection("VESPERA: NOCTURNE", "Dark Fantasy",
        "Ceremonial, axial", "Gothic pointed arches", ("serif", "cinzel"), ("serif", "cinzel"), 64, 8),
    "ATLAS": ArtDirection("HORIZON ATLAS", "Adventure & Exploration",
        "Editorial field map", "Contours and compass", ("serif", "cormorant"), ("sans", "cormorant"), 64, 8),
    "ORBIT": ArtDirection("ORBIT // VECTOR 09", "Science Fiction",
        "Modular aerospace console", "Orbital geometry and telemetry", ("sans", "space_grotesk"), ("sans", "space_grotesk"), 64, 8),
    "SYNAPSE": ArtDirection("SYNAPSE // NEURAL DISTRICT", "Cyberpunk & Digital Dystopia",
        "Offset blocks, split information columns", "Elevated tracks and broken circuits",
        ("mono", "ibm_plex_mono"), ("sans", "space_grotesk"), 72, 24),
    "ELYSIUM": ArtDirection("ELYSIUM — BEYOND THE VEIL", "Ethereal Fantasy & Surrealism",
        "Central axis, spaced peripheral elements", "Lunar arcs and botanical tendrils",
        ("serif", "cormorant_editorial"), ("serif", "cormorant_italic"), 88, 32),
})
