"""Select and validate structural layouts independently of drawing and color."""

from dataclasses import dataclass
from typing import Any, Mapping

from app.art_directions import ArtDirectionKey
from app.guidance import Box, CreativeSettings

COMPOSITION_THRESHOLD = 35
HUD_PLAY_AREA = (580, 320, 1340, 750)
TITLE_REGIONS = ("heading", "motif", "controls")
HUD_REGIONS = ("status", "telemetry", "objective", "controls")


@dataclass(frozen=True)
class Strategy:
    key: str
    title: tuple[Box, Box, Box]
    hud: tuple[Box, Box, Box, Box]
    controls: str = "row"
    align: str = "left"
    lateral: bool = False
    trajectory: bool = False


NW = (88, 90, 565, 298)
NE = (1355, 90, 1832, 298)
N = (675, 86, 1245, 284)
SW = (88, 790, 565, 993)
SE = (1355, 790, 1832, 993)
S = (647, 792, 1273, 995)
W = (88, 412, 557, 620)
E = (1363, 412, 1832, 620)

STRATEGIES = {
    "NOCTURNE": (
        Strategy("central-sanctuary", ((475, 88, 1445, 300), (545, 330, 1375, 767), (500, 813, 1420, 967)),
                 (NW, NE, SE, S), align="center"),
        Strategy("lateral-architecture", ((104, 151, 850, 405), (950, 112, 1798, 950), (108, 492, 719, 928)),
                 (W, NE, SE, SW), "stack", lateral=True),
        Strategy("monumental-nave", ((475, 515, 1445, 766), (258, 93, 1684, 475), (458, 806, 1462, 968)),
                 (N, E, W, S), align="center"),
    ),
    "ATLAS": (
        Strategy("horizontal-panorama", ((112, 94, 1044, 307), (105, 335, 1815, 744), (110, 789, 1120, 955)),
                 (NW, N, SE, S)),
        Strategy("diagonal-route", ((105, 147, 848, 393), (914, 104, 1800, 627), (954, 692, 1790, 965)),
                 (NW, E, SW, SE), "steps", lateral=True, trajectory=True),
        Strategy("modular-map", ((1005, 125, 1798, 381), (118, 108, 931, 961), (1015, 431, 1740, 926)),
                 (NE, W, SW, S), "stack", lateral=True),
    ),
    "ORBIT": (
        Strategy("central-core", ((406, 96, 1514, 320), (461, 343, 1459, 760), (506, 810, 1414, 966)),
                 (N, NE, SW, S), align="center"),
        Strategy("lateral-telemetry", ((104, 130, 879, 400), (959, 110, 1800, 957), (105, 494, 782, 922)),
                 (W, NE, SW, SE), "stack", lateral=True),
        Strategy("asymmetric-orbit", ((1017, 88, 1795, 308), (111, 185, 940, 944), (1015, 627, 1798, 950)),
                 (NE, NW, W, SE), "steps", lateral=True, trajectory=True),
    ),
    "SYNAPSE": (
        Strategy("urban-grid", ((110, 111, 1025, 349), (1100, 112, 1805, 916), (112, 458, 1022, 942)),
                 (NW, NE, SW, SE), "grid"),
        Strategy("stepped-district", ((113, 104, 902, 358), (983, 222, 1795, 928), (117, 488, 903, 939)),
                 (NW, E, SW, S), "steps", lateral=True),
        Strategy("diagonal-data-flow", ((122, 154, 899, 410), (967, 88, 1802, 580), (998, 626, 1798, 943)),
                 (W, NE, SE, SW), "steps", lateral=True, trajectory=True),
    ),
    "ELYSIUM": (
        Strategy("central-lunar-sanctuary", ((520, 108, 1400, 329), (655, 357, 1265, 762), (471, 824, 1449, 951)),
                 (NW, NE, SE, S), align="center"),
        Strategy("organic-asymmetry", ((1013, 274, 1798, 542), (121, 129, 893, 932), (1015, 641, 1786, 947)),
                 (NE, W, SE, S), "steps", lateral=True),
        Strategy("contemplative-expanse", ((136, 152, 1075, 412), (1137, 217, 1760, 741), (500, 814, 1420, 948)),
                 (NW, E, SW, S), align="center"),
    ),
}


def _overlap(a: Box, b: Box, gutter: int = 0) -> bool:
    return a[0] < b[2]+gutter and b[0] < a[2]+gutter and a[1] < b[3]+gutter and b[1] < a[3]+gutter


def validate_regions(boxes: tuple[Box, ...], *, hud: bool = False) -> None:
    for i, box in enumerate(boxes):
        x0, y0, x1, y1 = box
        if not (64 <= x0 < x1 <= 1856 and 64 <= y0 < y1 <= 1016 and x1-x0 >= 220 and y1-y0 >= 100):
            raise ValueError(f"Invalid screen region {box}")
        if any(_overlap(box, other, 20) for other in boxes[:i]) or (hud and _overlap(box, HUD_PLAY_AREA)):
            raise ValueError(f"Screen regions collide at {box}")


@dataclass(frozen=True)
class Composition:
    strategy: Strategy
    reason: str
    mirrored: bool
    ascending: bool

    def regions(self, kind: str) -> dict[str, Box]:
        boxes = self.strategy.hud if kind == "hud" else self.strategy.title
        if self.mirrored:
            boxes = tuple((1920-x1, y0, 1920-x0, y1) for x0, y0, x1, y1 in boxes)
        validate_regions(boxes, hud=kind == "hud")
        return dict(zip(HUD_REGIONS if kind == "hud" else TITLE_REGIONS, boxes))


def select_composition(theme: ArtDirectionKey, structure: Mapping[str, Any],
                       settings: CreativeSettings) -> Composition | None:
    if (settings.level != "composition" or settings.influence < COMPOSITION_THRESHOLD
            or not structure.get("available") or not structure.get("mass_center")):
        return None
    mass = structure["mass_center"]
    orientation = structure["orientation"]
    lateral = abs(mass["x"]-.5) >= .04
    diagonal = orientation in ("ascending", "descending")
    modular = structure["modularity"] >= .37
    clear = structure["openness"] >= .55
    # Each theme prioritizes different evidence. Reasons are stable wire keys.
    choices = {
        "NOCTURNE": ((lateral or diagonal, 1, "lateral_mass"), (orientation == "vertical", 2, "vertical_axis"),
                     (True, 0, "balanced_center")),
        "ATLAS": ((diagonal, 1, "diagonal_axis"), (modular or orientation == "vertical", 2, "modular_regions"),
                  (True, 0, "panoramic_axis")),
        "ORBIT": ((diagonal, 2, "diagonal_axis"), (lateral or modular, 1, "ordered_telemetry"),
                  (True, 0, "balanced_center")),
        "SYNAPSE": ((diagonal, 2, "diagonal_axis"), (lateral, 1, "lateral_mass"),
                    (True, 0, "urban_modules")),
        "ELYSIUM": ((lateral or diagonal, 1, "lateral_mass"), (clear, 2, "open_regions"),
                    (True, 0, "balanced_center")),
    }
    _, index, reason = next(choice for choice in choices[theme] if choice[0])
    strategy = STRATEGIES[theme][index]
    # Default native motif may be left or right. Place it on the side with
    # visual weight, keeping the opposite side available for interaction.
    motif = strategy.title[1]
    native_left = motif[0]+motif[2] < 1920
    mirrored = strategy.lateral and lateral and native_left != (mass["x"] < .5)
    return Composition(strategy, reason, mirrored, orientation == "ascending")
