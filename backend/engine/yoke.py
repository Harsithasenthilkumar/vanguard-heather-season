"""Lay out the yoke: stitch count at each stage, bands on those stages, and even increases."""

from __future__ import annotations

from .models import IncreaseRound

INCREASE_ROUNDS = 4  # neck -> s1 -> s2 -> s3 -> yoke end


def stage_targets(neck: int, yoke_end: int) -> list[int]:
    """Stitch counts that grow by the same ratio each time, from neck to yoke end."""
    ratio = (yoke_end / neck) ** (1 / INCREASE_ROUNDS)
    middle = [round(neck * ratio**i) for i in range(1, INCREASE_ROUNDS)]
    return [neck, *middle, yoke_end]


def increase_round(before: int, after: int) -> IncreaseRound:
    """Spread the increases evenly: increase after stitch floor((i + 0.5) * before / k)."""
    k = after - before
    if k < 0:
        raise ValueError(f"stitch count can't go down in the yoke ({before} to {after})")
    if k > before:
        raise ValueError(f"can't increase from {before} to {after} in one round (more than doubles)")
    positions = tuple(int((i + 0.5) * before / k) for i in range(k))
    return IncreaseRound(before=before, after=after, positions=positions)
