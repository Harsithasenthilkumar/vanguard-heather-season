"""Standard body measurements (actual body, before ease), in cm.

Source: Craft Yarn Council, Standards & Guidelines for Crochet and Knitting, standard body measurement
charts (yarnstandards.com). Where the chart gives a range, the middle of the range is used.
CYC has no XXS for anyone and no XS for men, so those sizes are not offered: use custom measurements.

Garment length is not a body measurement, so it is derived and labelled as our default:
women: back waist length + 15 cm (CYC's hip-length guide); men: back hip length (CYC);
children and babies: back waist length + 6 cm (our allowance to cover the tummy).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Group = Literal["women", "men", "kids"]


@dataclass(frozen=True)
class BodySize:
    key: str
    label: str
    chest: float
    neck_to_wrist: float  # centre back neck to wrist, arm straight
    cross_back: float  # shoulder to shoulder
    upper_arm: float
    armhole_depth: float
    length: float  # default garment length, shoulder to hem (see module notes)

    @property
    def arm_length(self) -> float:
        """Shoulder point to wrist."""
        return self.neck_to_wrist - self.cross_back / 2


def _mid(low: float, high: float | None = None) -> float:
    return low if high is None else round((low + high) / 2, 1)


def _woman(
    key: str,
    bust: tuple[float, float],
    nw: tuple[float, float],
    back_waist: float,
    cross: tuple[float, float | None],
    upper: float,
    arm: tuple[float, float],
) -> BodySize:
    return BodySize(key, key, _mid(*bust), _mid(*nw), _mid(*cross), upper, _mid(*arm), back_waist + 15)


def _man(
    key: str,
    chest: tuple[float, float],
    nw: tuple[float, float],
    back_hip: tuple[float, float | None],
    cross: tuple[float, float],
    upper: float,
    arm: tuple[float, float | None],
) -> BodySize:
    return BodySize(key, key, _mid(*chest), _mid(*nw), _mid(*cross), upper, _mid(*arm), _mid(*back_hip))


def _child(
    key: str, label: str, chest: float, nw: float, back_waist: float, cross: float, upper: float, arm: float
) -> BodySize:
    return BodySize(key, label, chest, nw, cross, upper, arm, back_waist + 6)


CHARTS: dict[Group, tuple[BodySize, ...]] = {
    "women": (
        _woman("XS", (71, 76), (66, 68.5), 42, (35.5, 37), 25, (15.5, 16.5)),
        _woman("S", (81, 86), (68.5, 70), 43, (37, 38), 26, (16.5, 17.5)),
        _woman("M", (91.5, 96.5), (71, 72.5), 43.5, (39.5, 40.5), 28, (17.5, 19)),
        _woman("L", (101.5, 106.5), (73.5, 75), 44.5, (42, 43), 30.5, (19, 20.5)),
        _woman("XL", (111.5, 117), (73.5, 75), 45, (44.5, None), 34.5, (20.5, 21.5)),
        _woman("XXL", (122, 127), (76.5, 77.5), 45.5, (45.5, None), 39.5, (21.5, 23)),
        _woman("3XL", (132, 137), (77.5, 79), 45.5, (45.5, None), 43, (23, 24)),
        _woman("4XL", (142, 147), (80, 81.5), 47, (47, None), 47, (24, 25.5)),
        _woman("5XL", (152, 158), (80, 81.5), 47, (47, None), 49.5, (25.5, 26.5)),
    ),
    "men": (
        _man("S", (86, 91.5), (81, 82.5), (58.5, 61), (39.5, 40.5), 30.5, (21.5, 23)),
        _man("M", (96.5, 101.5), (83.5, 85), (63.5, 66), (42, 43), 33, (23, 24)),
        _man("L", (106.5, 111.5), (86.5, 87.5), (66, 68.5), (44.5, 45.5), 38, (24, 25.5)),
        _man("XL", (116.5, 122), (89, 90), (71, None), (45.5, 47), 39.5, (25.5, 26)),
        _man("XXL", (127, 132), (91.5, 92.5), (73.5, None), (48, 51), 42, (28, None)),
        _man("3XL", (137, 142), (94, 95), (76, None), (48, 51), 44.5, (29, None)),
        _man("4XL", (147.5, 152), (96.5, 97.5), (76, None), (51, 54.5), 47, (30.5, None)),
        _man("5XL", (157.5, 162.5), (99, 100.5), (79, None), (56, 57), 48, (32, None)),
    ),
    # Age bands the website shows, each mapped to the nearest CYC column (in brackets).
    "kids": (
        _child("0-4m", "0–4 months", 40.5, 26.5, 15.5, 18.5, 14, 8.5),  # 3 months
        _child("4-6m", "4–6 months", 43, 29, 17.5, 19.5, 15.5, 9),  # 6 months
        _child("6-12m", "6–12 months", 45.5, 31.5, 19, 21, 16.5, 9.5),  # 12 months
        _child("1-2y", "1–2 years", 48, 35.5, 20.5, 21.5, 17.5, 10),  # 18 months
        _child("3-4y", "3–4 years", 58.5, 49.5, 24, 25, 19, 12),  # 4 years
        _child("5-6y", "5–6 years", 63.5, 52, 26.5, 26, 20.5, 12.5),  # 6 years
        _child("7-8y", "7–8 years", 67, 56, 31.5, 27, 21.5, 14),  # 8 years
        _child("9-10y", "9–10 years", 71, 61, 35.5, 28.5, 22, 15.5),  # 10 years
        _child("11-12y", "11–12 years", 76, 66, 38, 30.5, 23, 16.5),  # 12 years
        _child("13-15y", "13–15 years", 80, 68.5, 39.5, 31, 23.5, 17.5),  # 14 years
        _child("16-17y", "16–17 years", 82.5, 71, 40.5, 33, 24, 19),  # 16 years
    ),
}


def find(group: Group, key: str) -> BodySize:
    for size in CHARTS[group]:
        if size.key == key:
            return size
    raise ValueError(f"size must be one of: {', '.join(s.key for s in CHARTS[group])}")


def nearest(group: Group, chest: float) -> BodySize:
    """The chart size closest to a custom chest, for the measurements the person didn't give."""
    return min(CHARTS[group], key=lambda s: abs(s.chest - chest))


# Head circumference, top of each CYC range (cm): a neck opening has to pass over the head.
HEAD_CM: dict[str, float] = {"baby": 40.5, "toddler": 46, "child": 51, "tween": 56, "women": 58.5, "men": 61}
_KIDS_HEAD = {
    "0-4m": "baby",
    "4-6m": "baby",
    "6-12m": "baby",
    "1-2y": "toddler",
    "3-4y": "child",
    "5-6y": "child",
    "7-8y": "child",
    "9-10y": "child",
    "11-12y": "tween",
    "13-15y": "tween",
    "16-17y": "tween",
}


def head(group: Group, size: BodySize) -> float:
    return HEAD_CM[_KIDS_HEAD[size.key]] if group == "kids" else HEAD_CM[group]
