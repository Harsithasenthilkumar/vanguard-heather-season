"""Small knitting calculators. Each takes the request body as a dict and returns a dict."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


def _positive(data: dict[str, Any], key: str, high: float = 1000) -> float:
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value <= high:
        raise ValueError(f"{key} must be a number above 0 and at most {high:g}")
    return float(value)


def _whole(data: dict[str, Any], key: str, low: int, high: int) -> int:
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{key} must be a whole number from {low} to {high}")
    return value


def gauge_from_swatch(data: dict[str, Any]) -> dict[str, Any]:
    """'I counted 20 stitches across 9 cm and 28 rows down 9.5 cm' -> stitches and rows per 10 cm."""
    sts = _positive(data, "stitches", 200) / _positive(data, "width_cm", 50) * 10
    rows = _positive(data, "rows", 200) / _positive(data, "height_cm", 50) * 10
    return {"sts_per_10cm": round(sts, 1), "rows_per_10cm": round(rows, 1)}


def gauge_converter(data: dict[str, Any]) -> dict[str, Any]:
    """A count written for the pattern's gauge, re-worked for your own gauge so the width stays the same."""
    count = _whole(data, "count", 1, 2000)
    pattern_gauge = _positive(data, "pattern_sts_per_10cm", 60)
    your_gauge = _positive(data, "your_sts_per_10cm", 60)
    width_cm = count / pattern_gauge * 10
    new_count = round(width_cm * your_gauge / 10)
    return {"width_cm": round(width_cm, 1), "your_count": new_count, "even_count": 2 * round(new_count / 2)}


def spread_evenly(data: dict[str, Any]) -> dict[str, Any]:
    """'Increase 12 stitches evenly across 100' -> instructions a knitter can follow round by round."""
    current = _whole(data, "current", 2, 2000)
    change = _whole(data, "change", -1000, 1000)
    if change == 0:
        raise ValueError("change must not be 0: use a positive number to increase, negative to decrease")
    if change > current:
        raise ValueError("you can increase at most once per stitch in one round")
    if -change > current // 2:
        raise ValueError("each decrease uses 2 stitches, so you can decrease at most half the stitches")

    k = abs(change)
    q, r = divmod(current, k)  # r groups get one extra stitch
    if change > 0:
        groups = [(r, f"K{q + 1}, M1"), (k - r, f"K{q}, M1")]
    else:
        groups = [(r, f"K{q - 1}, K2tog"), (k - r, f"K{q - 2}, K2tog")]
    steps = [f"({text}) {n} times" for n, text in groups if n > 0]
    return {"instructions": ", then ".join(steps), "result": current + change}


CALCULATORS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "gauge-from-swatch": gauge_from_swatch,
    "gauge-converter": gauge_converter,
    "spread-evenly": spread_evenly,
}


def calculate(tool: str, data: dict[str, Any]) -> dict[str, Any]:
    if tool not in CALCULATORS:
        raise ValueError(f"unknown calculator '{tool}'. Choose one of: {', '.join(CALCULATORS)}")
    return CALCULATORS[tool](data)
