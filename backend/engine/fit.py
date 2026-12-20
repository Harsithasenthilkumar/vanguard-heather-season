"""Make a motif knittable: scale it, correct for non-square stitches,
and fit its repeat to a stitch count."""

from __future__ import annotations

from .models import Grid

MAX_CHANGE = 0.05  # largest allowed change to a stitch count, as a share
MAX_PADDING = 3  # background columns we may add to a tile to make it fit


def enlarge(grid: Grid, factor: int) -> Grid:
    """Each motif square becomes factor x factor stitches."""
    return [[v for v in row for _ in range(factor)] for row in grid for _ in range(factor)]


def stretch_for_gauge(grid: Grid, sts: float, rows: float) -> Grid:
    """Stitches are wider than they are tall, so add rows to keep shapes in proportion."""
    height = len(grid)
    new_height = max(1, round(height * rows / sts))
    return [grid[min(height - 1, int((r + 0.5) * height / new_height))][:] for r in range(new_height)]


def pad(grid: Grid, columns: int) -> Grid:
    """Add background columns, split between both sides, so the motif stays centred."""
    left = columns // 2
    right = columns - left
    return [[0] * left + row + [0] * right for row in grid]


def fit_repeat(target: int, width: int, max_padding: int = MAX_PADDING) -> tuple[int, int]:
    """Choose padding and a stitch count so the tile repeats a whole number of times.

    Returns (padding, stitches). Raises if every option moves the count more than MAX_CHANGE.
    """
    best: tuple[int, int, int] | None = None  # (change, padding, stitches)
    for padding in range(max_padding + 1):
        w = width + padding
        repeats = max(1, round(target / w))
        stitches = w * repeats
        change = abs(stitches - target)
        if best is None or change < best[0]:
            best = (change, padding, stitches)
    assert best is not None
    change, padding, stitches = best
    if change / target > MAX_CHANGE:
        raise ValueError(
            f"this design ({width} stitches wide) can't repeat evenly around {target} stitches "
            f"without changing the size by more than {MAX_CHANGE:.0%}. Try a smaller scale or another motif."
        )
    return padding, stitches
