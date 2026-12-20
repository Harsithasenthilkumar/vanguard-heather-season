"""Tidy a motif an AI drew into one we can knit: a fixed size, mirrored left to right, and balanced.

The AI draws freely; this makes the result consistent. Every motif then goes through the same fit,
gauge and float checks as any other design.
"""

from __future__ import annotations

from collections.abc import Sequence

from .models import Grid

SIZE = 11  # stitches across and rows down
MIN_ROWS = 5
FILL_RANGE = (0.15, 0.7)  # share of pattern stitches a balanced motif has


def tidy(rows: Sequence[str]) -> Grid:
    clean = ["".join(ch for ch in row if ch in "#.") for row in rows]
    clean = [row for row in clean if row][:SIZE]
    while clean and "#" not in clean[0]:
        clean.pop(0)
    while clean and "#" not in clean[-1]:
        clean.pop()
    if len(clean) < MIN_ROWS:
        raise ValueError("the AI design came out too small. Press Generate again.")
    # Mirror whichever half gives the better balance: the AI sometimes draws more on one side.
    grid = min((_mirrored(clean, side) for side in ("left", "right")), key=lambda g: abs(_fill(g) - 0.4))
    if not FILL_RANGE[0] <= _fill(grid) <= FILL_RANGE[1]:
        raise ValueError("the AI design came out too empty or too solid. Press Generate again.")
    return grid


def _mirrored(rows: Sequence[str], side: str) -> Grid:
    middle = SIZE // 2
    grid = []
    for row in rows:
        padded = (row + "." * SIZE)[:SIZE]
        half = padded[: middle + 1] if side == "left" else padded[middle:][::-1]  # half plus the middle stitch
        full = half + half[:middle][::-1]
        grid.append([1 if ch == "#" else 0 for ch in full])
    return grid


def _fill(grid: Grid) -> float:
    return sum(map(sum, grid)) / (len(grid) * SIZE)


def as_rows(grid: Grid) -> list[str]:
    return ["".join("#" if v else "." for v in row) for row in grid]
