"""Break up long runs of one colour so the unused yarn never floats too far.

The tile repeats around the round, so each row is treated as a circle:
a run that crosses the tile's right edge carries on at its left edge.
"""

from __future__ import annotations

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


def break_floats(grid: Grid, limit: int) -> tuple[Grid, list[tuple[int, int]]]:
    """Flip the fewest stitches, spaced evenly, so no run is longer than limit.

    Rows that use one colour only are knitted with that colour alone, so they have no floats.
    """
    out = [row[:] for row in grid]
    added: list[tuple[int, int]] = []
    for r, row in enumerate(grid):
        if len(set(row)) < 2:
            continue
        width = len(row)
        for start, length in _cyclic_runs(row):
            if length <= limit:
                continue
            flips = ceil((length - limit) / (limit + 1))
            for j in range(1, flips + 1):
                c = (start + (j * (length + 1)) // (flips + 1) - 1) % width
                out[r][c] = 1 - out[r][c]
                added.append((r, c))
    return out, added


def longest_float(grid: Grid) -> int:
    """Longest same-colour run in any two-colour row, wrapping round. 0 if there is none."""
    longest = 0
    for row in grid:
        if len(set(row)) == 2:
            longest = max(longest, max(length for _, length in _cyclic_runs(row)))
    return longest
