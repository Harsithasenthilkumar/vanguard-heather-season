"""Check a motif traced from an AI picture: trim it, and make sure it's a real shape we can knit.

Unlike the AI text motif, it isn't mirrored or forced to 11x11: the picture decides the shape.
"""

from __future__ import annotations

from collections.abc import Sequence

from .models import MAX_CUSTOM_SIZE, Grid

MIN_SIZE = 5
MIN_MAIN_PART = 4
FILL_RANGE = (0.12, 0.8)  # share of pattern stitches a clear shape has


def _components(grid: Grid) -> list[list[tuple[int, int]]]:
    height, width = len(grid), len(grid[0])
    seen = [[False] * width for _ in range(height)]
    parts: list[list[tuple[int, int]]] = []
    for r in range(height):
        for c in range(width):
            if not grid[r][c] or seen[r][c]:
                continue
            part: list[tuple[int, int]] = []
            stack = [(r, c)]
            seen[r][c] = True
            while stack:
                cr, cc = stack.pop()
                part.append((cr, cc))
                for dr in (-1, 0, 1):
                    nr = cr + dr
                    if not 0 <= nr < height:
                        continue
                    for dc in (-1, 0, 1):
                        nc = cc + dc
                        if (dr or dc) and 0 <= nc < width and grid[nr][nc] and not seen[nr][nc]:
                            seen[nr][nc] = True
                            stack.append((nr, nc))
            parts.append(part)
    return parts


def _drop_specks(grid: Grid) -> tuple[Grid, int]:
    parts = _components(grid)
    if not parts:
        return grid, 0
    largest = max(len(p) for p in parts)
    if largest < MIN_MAIN_PART:
        return grid, largest
    cleaned = [row[:] for row in grid]
    for part in parts:
        if len(part) == 1:
            r, c = part[0]
            cleaned[r][c] = 0
    return cleaned, largest


def tidy(rows: Sequence[str]) -> Grid:
    if isinstance(rows, (str, bytes)):
        raise ValueError("the traced picture must be rows of # and . all the same length")
    clean = [row for row in ("".join(ch for ch in r if ch in "#.") for r in rows) if row]
    if not clean or len({len(r) for r in clean}) != 1:
        raise ValueError("the traced picture must be rows of # and . all the same length")
    grid = [[1 if ch == "#" else 0 for ch in row] for row in clean]
    grid, largest = _drop_specks(grid)
    filled_rows = [i for i, row in enumerate(grid) if any(row)]
    filled_cols = [j for j in range(len(grid[0])) if any(row[j] for row in grid)]
    if not filled_rows:
        raise ValueError("the AI picture came out empty. Try again or describe it another way.")
    grid = [row[filled_cols[0] : filled_cols[-1] + 1] for row in grid[filled_rows[0] : filled_rows[-1] + 1]]
    height, width = len(grid), len(grid[0])
    if height > MAX_CUSTOM_SIZE or width > MAX_CUSTOM_SIZE:
        raise ValueError(f"the traced picture must be at most {MAX_CUSTOM_SIZE} stitches each way")
    if height < MIN_SIZE or width < MIN_SIZE:
        raise ValueError("the AI picture came out too small. Try again.")
    fill = sum(map(sum, grid)) / (height * width)
    if not FILL_RANGE[0] <= fill <= FILL_RANGE[1]:
        raise ValueError("the AI picture came out too faint or too solid to knit. Try again.")
    if largest < MIN_MAIN_PART:
        raise ValueError("the AI picture came out too scattered to knit. Try again.")
    return grid
