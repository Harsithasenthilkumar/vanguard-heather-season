"""Keep floats short without changing the design.

When one colour runs for many stitches, the other yarn is carried (floats) behind the work.
Knitters secure a long float by catching (trapping) it behind a stitch partway along. This module
says where to catch, so no stretch of carried yarn is longer than the limit; the chart stays as drawn.

The tile repeats around the round, so each row is treated as a circle: a run that crosses the
tile's right edge carries on at its left edge.
"""

from __future__ import annotations

from collections.abc import Iterable
from math import ceil

from .models import Grid


def _cyclic_runs(row: list[int]) -> list[tuple[int, int]]:
    """(start, length) of each same-colour run, wrapping round. Row must have both colours."""
    width = len(row)
    start = next(i for i in range(width) if row[i] != row[i - 1])  # first colour change
    runs: list[tuple[int, int]] = []
    i = start
    while True:
        length = 1
        while row[(i + length) % width] == row[i] and length < width:
            length += 1
        runs.append((i, length))
        i = (i + length) % width
        if i == start:
            return runs


def float_catches(grid: Grid, limit: int) -> list[tuple[int, int]]:
    """(row, col) of each stitch behind which the carried yarn must be caught.

    Uses the fewest catches, spaced evenly. Rows in one colour only are knitted with that colour
    alone, so nothing is carried and they need none.
    """
    catches: list[tuple[int, int]] = []
    for r, row in enumerate(grid):
        if len(set(row)) < 2:
            continue
        width = len(row)
        for start, length in _cyclic_runs(row):
            if length <= limit:
                continue
            count = ceil((length - limit) / (limit + 1))
            for j in range(1, count + 1):
                catches.append((r, (start + (j * (length + 1)) // (count + 1) - 1) % width))
    return catches


def longest_float(grid: Grid, catches: Iterable[tuple[int, int]] = ()) -> int:
    """Longest stretch of carried yarn in any two-colour row, wrapping round, after the catches."""
    caught = set(catches)
    longest = 0
    for r, row in enumerate(grid):
        if len(set(row)) < 2:
            continue
        width = len(row)
        for start, length in _cyclic_runs(row):
            stretch = 0
            for k in range(length):
                if (r, (start + k) % width) in caught:
                    stretch = 0
                else:
                    stretch += 1
                    longest = max(longest, stretch)
    return longest
