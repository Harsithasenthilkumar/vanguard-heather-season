"""Request and result types. Validation happens once, here, at the entry point."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Literal

from .styles import KIDS_FLOAT_LIMIT, NECKS, STYLES, Neck

Grid = list[list[int]]  # 1 = pattern colour, 0 = background colour
Scale = Literal["S", "M", "L"]
Level = Literal["beginner", "intermediate", "expert"]

HEX_COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")
SCALE_FACTOR: dict[str, int] = {"S": 1, "M": 2, "L": 3}
MAX_CUSTOM_SIZE = 24


@dataclass(frozen=True)
class TextMotif:
    text: str  # a short phrase, knitted in a 5x7 stitch font




@dataclass(frozen=True)
class AIMotif:
    rows: tuple[str, ...]  # drawn by the AI from the quiz; tidied by engine.aimotif


@dataclass(frozen=True)
class PictureMotif:
    rows: tuple[str, ...]  # traced from an AI-drawn picture; checked by engine.picture


Motif = str | tuple[str, ...] | TextMotif | AIMotif | PictureMotif  # library, custom, phrase, AI text or AI picture


@dataclass(frozen=True)
class LevelRules:
    float_limit: int  # longest run of one colour the knitter has to carry
    bands: tuple[int, ...]
    scales: tuple[str, ...]
    motifs: tuple[str, ...] | None  # None means every library motif
    custom: bool  # may draw or upload their own motif
    text: bool  # may knit a phrase


LEVELS: dict[str, LevelRules] = {
    "beginner": LevelRules(
        3, (1,), ("S",), ("hearts", "diamonds", "pine", "paw", "star", "snowman", "mitten"), custom=False, text=False
    ),
    "intermediate": LevelRules(5, (1, 3), ("S", "M"), None, custom=False, text=True),
    "expert": LevelRules(7, (1, 3), ("S", "M", "L"), None, custom=True, text=True),
}


@dataclass(frozen=True)
class Gauge:
    sts: float  # stitches per 10 cm
    rows: float  # rows per 10 cm


@dataclass(frozen=True)
class DesignRequest:
    chest_cm: float
    ease_cm: float
    gauge: Gauge
    colours: tuple[str, str]
    motif: Motif
    bands: int
    scale: Scale
    level: Level
    style: str  # a key of styles.STYLES
    neck: Neck | None = None  # None keeps the style's own neckline

    @property
    def float_limit(self) -> int:
        limit = LEVELS[self.level].float_limit
        return min(limit, KIDS_FLOAT_LIMIT) if STYLES[self.style].group == "kids" else limit

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DesignRequest:
        chest = _number(data, "chest_cm", 45, 160)
        ease = _number(data, "ease_cm", 0, 30)

        gauge_raw = data.get("gauge")
        if not isinstance(gauge_raw, dict):
            raise ValueError("gauge must be an object like {\"sts\": 22, \"rows\": 30}")
        gauge = Gauge(
            sts=_number(gauge_raw, "sts", 10, 40, label="gauge.sts"),
            rows=_number(gauge_raw, "rows", 10, 50, label="gauge.rows"),
        )

        colours = data.get("colours")
        if (
            not isinstance(colours, list)
            or len(colours) != 2
            or not all(isinstance(c, str) and HEX_COLOUR.match(c) for c in colours)
        ):
            raise ValueError("colours must be exactly 2 hex colours like \"#1F3A5F\"")
        if colours[0].lower() == colours[1].lower():
            raise ValueError("the two colours must be different")

        bands = data.get("bands")
        if bands not in (1, 3):
            raise ValueError("bands must be 1 or 3")

        scale = data.get("scale")
        if scale not in SCALE_FACTOR:
            raise ValueError("scale must be S, M or L")

        style = data.get("style")
        if style not in STYLES:
            raise ValueError(f"style must be one of: {', '.join(STYLES)}")

        level = data.get("level")
        if level not in LEVELS:
            raise ValueError("level must be beginner, intermediate or expert")
        motif = _motif(data.get("motif"))
        _check_level(LEVELS[level], level, motif, bands, scale)

        neck = data.get("neck")
        if neck is not None and neck not in NECKS:
            raise ValueError(f"neck must be one of: {', '.join(NECKS)}")

        return cls(
            chest_cm=chest,
            ease_cm=ease,
            gauge=gauge,
            colours=(colours[0], colours[1]),
            motif=motif,
            bands=bands,
            scale=scale,
            level=level,
            style=style,
            neck=neck,
        )


def _check_level(rules: LevelRules, level: str, motif: Motif, bands: int, scale: str) -> None:
    """Each level only offers what a knitter at that level can manage. Say what to change, never adjust."""
    if bands not in rules.bands:
        allowed = " or ".join(map(str, rules.bands))
        raise ValueError(f"{level} level uses {allowed} band(s). Pick a higher level for more.")
    if scale not in rules.scales:
        raise ValueError(f"{level} level offers scale {' or '.join(rules.scales)}.")
    if isinstance(motif, (AIMotif, PictureMotif)):
        return  # AI-designed motifs suit every level: catches keep floats within the level's limit
    if isinstance(motif, TextMotif):
        if not rules.text:
            raise ValueError("knitting a phrase is for intermediate and expert levels.")
        return
    if isinstance(motif, tuple):
        if not rules.custom:
            raise ValueError("drawing or uploading your own motif is for expert level.")
    elif rules.motifs is not None and motif not in rules.motifs:
        raise ValueError(f"{level} level motifs are: {', '.join(rules.motifs)}.")


def _number(data: dict[str, Any], key: str, low: float, high: float, label: str | None = None) -> float:
    name = label or key
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low:g} and {high:g}")
    return float(value)


def _motif(value: Any) -> Motif:
    if isinstance(value, str):
        return value
    if isinstance(value, dict) and isinstance(value.get("text"), str):
        return TextMotif(value["text"])
    if isinstance(value, dict) and isinstance(value.get("ai"), list):
        rows = value["ai"]
        if not rows or len(rows) > MAX_CUSTOM_SIZE or not all(isinstance(r, str) for r in rows):
            raise ValueError("ai motif must be a list of rows made of # and .")
        return AIMotif(tuple(rows))
    if isinstance(value, dict) and isinstance(value.get("picture"), list):
        rows = value["picture"]
        if not rows or len(rows) > MAX_CUSTOM_SIZE or not all(isinstance(r, str) for r in rows):
            raise ValueError("picture motif must be a list of rows made of # and .")
        return PictureMotif(tuple(rows))
    if isinstance(value, dict) and isinstance(value.get("custom"), list):
        rows = value["custom"]
        if not rows or not all(isinstance(r, str) for r in rows):
            raise ValueError("custom motif must be a list of rows made of # and .")
        return tuple(rows)
    raise ValueError(
        "motif must be a library name, {\"custom\": [...]}, {\"text\": \"...\"}, {\"ai\": [...]} "
        "or {\"picture\": [...]}"
    )


@dataclass(frozen=True)
class StitchCounts:
    body: int  # round at the chest, after the underarm cast-ons
    neck: int
    upper_sleeve: int
    wrist: int
    underarm: int  # stitches cast on (or held) at each underarm
    sleeve_on_hold: int  # stitches put on hold for each sleeve at the divide
    yoke_end: int  # stitches on the needle just before the divide


@dataclass(frozen=True)
class Band:
    kind: Literal["border", "main"]
    stitches: int  # stitch count of the round this band is knitted on
    tile_width: int
    repeats: int
    chart: Grid  # one tile, after scaling and gauge stretch; exactly the design
    catch_stitches: tuple[tuple[int, int], ...]  # (row, col): catch the carried yarn behind this stitch


@dataclass(frozen=True)
class IncreaseRound:
    before: int
    after: int
    positions: tuple[int, ...]  # increase after these stitch indexes (0-based)


@dataclass(frozen=True)
class Section:
    section: str
    steps: tuple[str, ...]


@dataclass(frozen=True)
class DesignResult:
    counts: StitchCounts
    bands: tuple[Band, ...]
    increases: tuple[IncreaseRound, ...]
    instructions: tuple[Section, ...]
    warnings: tuple[str, ...]
    main_motif: tuple[str, ...]  # the main band's motif before scaling, as rows of '#' and '.'
