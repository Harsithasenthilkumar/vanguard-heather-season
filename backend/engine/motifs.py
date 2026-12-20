"""Motif text files and custom grids: '#' is pattern, '.' is background."""

from __future__ import annotations

from collections.abc import Sequence
from functools import cache
from pathlib import Path

from . import aimotif, lettering, picture
from .models import MAX_CUSTOM_SIZE, AIMotif, Grid, Motif, PictureMotif, TextMotif

MOTIF_DIR = Path(__file__).parent / "motifs"
BORDER_NAME = "border"


def parse(rows: Sequence[str], name: str = "motif") -> Grid:
    rows = [r.strip() for r in rows if r.strip()]
    if not rows:
        raise ValueError(f"{name} is empty")
    width = len(rows[0])
    if any(len(r) != width for r in rows):
        raise ValueError(f"{name}: every row must be the same length")
    if any(ch not in "#." for r in rows for ch in r):
        raise ValueError(f"{name}: use only # and .")
    grid = [[1 if ch == "#" else 0 for ch in r] for r in rows]
    if not any(any(r) for r in grid):
        raise ValueError(f"{name} has no pattern stitches (#)")
    return grid


def parse_custom(rows: Sequence[str]) -> Grid:
    grid = parse(rows, "custom motif")
    if len(grid) > MAX_CUSTOM_SIZE or len(grid[0]) > MAX_CUSTOM_SIZE:
        raise ValueError(f"custom motif must be at most {MAX_CUSTOM_SIZE}x{MAX_CUSTOM_SIZE}")
    return grid


@cache
def library() -> dict[str, Grid]:
    return {p.stem: parse(p.read_text().splitlines(), p.stem) for p in sorted(MOTIF_DIR.glob("*.txt"))}


def load(name: str) -> Grid:
    motifs = library()
    if name not in motifs or name == BORDER_NAME:
        choices = ", ".join(n for n in motifs if n != BORDER_NAME)
        raise ValueError(f"unknown motif '{name}'. Choose one of: {choices}")
    return motifs[name]


def border() -> Grid:
    return library()[BORDER_NAME]


def to_grid(motif: Motif) -> Grid:
    """Any kind of motif (library name, phrase, AI design or custom drawing) as a grid."""
    if isinstance(motif, TextMotif):
        return lettering.text_grid(motif.text)
    if isinstance(motif, AIMotif):
        return aimotif.tidy(motif.rows)
    if isinstance(motif, PictureMotif):
        return picture.tidy(motif.rows)
    if isinstance(motif, tuple):
        return parse_custom(motif)
    return load(motif)
