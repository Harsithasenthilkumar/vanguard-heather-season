import re

import pytest

from engine.calculators import calculate


def test_gauge_from_swatch():
    out = calculate("gauge-from-swatch", {"stitches": 20, "width_cm": 9, "rows": 28, "height_cm": 9.5})
    assert out == {"sts_per_10cm": 22.2, "rows_per_10cm": 29.5}


def test_gauge_converter_keeps_width():
    out = calculate("gauge-converter", {"count": 100, "pattern_sts_per_10cm": 20, "your_sts_per_10cm": 22})
    assert out == {"width_cm": 50.0, "your_count": 110, "even_count": 110}


def _total(instructions: str) -> tuple[int, int]:
    """Stitches used and stitches made, from text like '(K9, M1) 4 times, then (K8, M1) 8 times'."""
    used = made = 0
    for knit, kind, times in re.findall(r"\(K(\d+), (M1|K2tog)\) (\d+) times", instructions):
        n = int(times)
        if kind == "M1":
            used += int(knit) * n
            made += (int(knit) + 1) * n
        else:
            used += (int(knit) + 2) * n
            made += (int(knit) + 1) * n
    return used, made


@pytest.mark.parametrize("current,change", [(96, 12), (100, 12), (100, -12), (60, -30), (7, 7)])
def test_spread_evenly_uses_every_stitch(current, change):
    out = calculate("spread-evenly", {"current": current, "change": change})
    assert _total(out["instructions"]) == (current, current + change)
    assert out["result"] == current + change


@pytest.mark.parametrize("tool,data", [
    ("spread-evenly", {"current": 10, "change": 11}),
    ("spread-evenly", {"current": 10, "change": -6}),
    ("spread-evenly", {"current": 10, "change": 0}),
    ("gauge-from-swatch", {"stitches": 20, "width_cm": 0, "rows": 28, "height_cm": 9}),
    ("buttonhole", {}),
])
def test_bad_input_raises(tool, data):
    with pytest.raises(ValueError):
        calculate(tool, data)
