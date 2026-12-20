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


def needs_gap(grid: Grid) -> bool:
    """A motif touching both side edges needs a gap column so repeats don't merge (unless its base is solid)."""
    if not grid or not grid[0]:
        return False
    left = any(row[0] == 1 for row in grid)
    right = any(row[-1] == 1 for row in grid)
    solid_base = all(v == 1 for v in grid[-1])
    return left and right and not solid_base


def fit_repeat(
    target: int,
    width: int,
    max_padding: int = MAX_PADDING,
    min_padding: int = 0,
) -> tuple[int, int]:
    """Choose padding and a stitch count so the tile repeats a whole number of times.

    Returns (padding, stitches). Raises if every option moves the count more than MAX_CHANGE.
    """
    best: tuple[int, int, int] | None = None  # (change, padding, stitches)
    upper = max(max_padding, min_padding + MAX_PADDING)
    for padding in range(min_padding, upper + 1):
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
