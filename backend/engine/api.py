"""The one entry point: a validated request in, a knittable design out."""

from __future__ import annotations

from typing import Literal

from . import fit, floats, lettering, motifs, sizing, yoke
from .models import SCALE_FACTOR, Band, DesignRequest, DesignResult, Grid, TextMotif

MIN_CONTRAST_WARNING = 3.0


def _band(kind: Literal["border", "main"], grid: Grid, target: int, req: DesignRequest) -> Band:
    factor = SCALE_FACTOR[req.scale] if kind == "main" else 1
    tile = fit.stretch_for_gauge(fit.enlarge(grid, factor), req.gauge.sts, req.gauge.rows)
    # A phrase can take any amount of space between repeats; a picture motif can't.
    is_text = kind == "main" and isinstance(req.motif, TextMotif)
    max_padding = len(tile[0]) // 2 if is_text else fit.MAX_PADDING
    padding, stitches = fit.fit_repeat(target, len(tile[0]), max_padding)
    tile = fit.pad(tile, padding)
    chart, added = floats.break_floats(tile, req.float_limit)
    width = len(chart[0])
    return Band(
        kind=kind,
        stitches=stitches,
        tile_width=width,
        repeats=stitches // width,
        chart=chart,
        added_stitches=tuple(added),
    )


def _contrast(a: str, b: str) -> float:
    def luminance(hex_colour: str) -> float:
        channels = [int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def run(req: DesignRequest) -> DesignResult:
    counts = sizing.stitch_counts(req)
    if isinstance(req.motif, TextMotif):
        main_grid = lettering.text_grid(req.motif.text)
    elif isinstance(req.motif, tuple):
        main_grid = motifs.parse_custom(req.motif)
    else:
        main_grid = motifs.load(req.motif)

    targets = yoke.stage_targets(counts.neck, counts.yoke_end)
    layout: list[tuple[Literal["border", "main"], int]] = (
        [("border", 1), ("main", 2), ("border", 3)] if req.bands == 3 else [("main", 2)]
    )
    bands = [
        _band(kind, motifs.border() if kind == "border" else main_grid, targets[stage], req)
        for kind, stage in layout
    ]

    stages = list(targets)
    for (_, stage), band in zip(layout, bands, strict=True):
        stages[stage] = band.stitches
    increases = tuple(yoke.increase_round(a, b) for a, b in zip(stages, stages[1:], strict=False))

    warnings = []
    if _contrast(*req.colours) < MIN_CONTRAST_WARNING:
        warnings.append("Your two colours are close in brightness, so the pattern may be hard to see.")
    added_total = sum(len(b.added_stitches) for b in bands)
    if added_total:
        warnings.append(
            f"We added {added_total} contrast stitches to keep floats at {req.float_limit} or less."
        )

    return DesignResult(counts=counts, bands=tuple(bands), increases=increases, warnings=tuple(warnings))
