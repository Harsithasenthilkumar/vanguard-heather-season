"""The 9 base sweater styles. Each is a round-yoke pullover knitted top down; styles differ in
neck, hem, cuffs, sleeves and length, never in how the yoke is built."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

Neck = Literal["rib", "mock", "turtle", "rolled"]
Edge = Literal["rib", "frill", "rolled"]
Sleeve = Literal["tapered", "balloon"]


@dataclass(frozen=True)
class StyleSpec:
    label: str
    group: Literal["women", "men", "kids"]
    neck: Neck
    neck_cm: float
    hem: Edge
    hem_cm: float
    cuff: Edge
    cuff_cm: float
    sleeve: Sleeve
    cropped: bool
    default_ease_cm: float  # the website's starting value; the knitter can change it


STYLES: dict[str, StyleSpec] = {
    "women-balloon": StyleSpec("Cropped balloon", "women", "mock", 6, "rib", 4, "rib", 5, "balloon", True, 15),
    "women-ruffle": StyleSpec("Ruffle trim", "women", "rib", 2.5, "frill", 0, "frill", 0, "tapered", False, 8),
    "women-rollneck": StyleSpec("Relaxed roll neck", "women", "rolled", 5, "rolled", 3, "rib", 5, "tapered", False, 12),
    "men-crew": StyleSpec("Classic crew", "men", "rib", 2.5, "rib", 5, "rib", 5, "tapered", False, 10),
    "men-turtle": StyleSpec("Folded turtleneck", "men", "turtle", 18, "rib", 6, "rib", 6, "tapered", False, 10),
    "men-rugged": StyleSpec("Rugged rolled edge", "men", "rolled", 5, "rolled", 4, "rolled", 4, "tapered", False, 12),
    "kids-classic": StyleSpec("Classic", "kids", "rib", 2, "rib", 3, "rib", 3, "tapered", False, 8),
    "kids-rolled": StyleSpec("Rolled edges", "kids", "rolled", 3, "rolled", 3, "rolled", 3, "tapered", False, 10),
    "kids-mini-turtle": StyleSpec("Mini turtleneck", "kids", "mock", 6, "rib", 3, "rib", 3, "tapered", False, 8),
}
KIDS_FLOAT_LIMIT = 3  # short floats so small fingers don't catch in them


# Neck height when someone picks a different round-yoke neckline from the style's own.
NECKS: tuple[Neck, ...] = ("rib", "mock", "turtle", "rolled")
NECK_CM: dict[str, dict[Neck, float]] = {
    "adult": {"rib": 2.5, "mock": 6, "turtle": 18, "rolled": 5},
    "kids": {"rib": 2, "mock": 5, "turtle": 10, "rolled": 3},
}


def with_neck(style: str, neck: Neck | None) -> StyleSpec:
    """The style, with its neckline swapped if the person chose another one."""
    spec = STYLES[style]
    if neck is None or neck == spec.neck:
        return spec
    heights = NECK_CM["kids" if spec.group == "kids" else "adult"]
    return replace(spec, neck=neck, neck_cm=heights[neck])
