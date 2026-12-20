"""The one entry point: a validated request in, a knittable design out."""

from __future__ import annotations

from typing import Literal

from . import aimotif, fit, floats, motifs, pattern, sizing, yoke
from .models import SCALE_FACTOR, Band, DesignRequest, DesignResult, Grid, TextMotif

MIN_CONTRAST_WARNING = 3.0


def _band(kind: Literal["border", "main"], grid: Grid, target: int, req: DesignRequest) -> Band:
    factor = SCALE_FACTOR[req.scale] if kind == "main" else 1
    tile = fit.stretch_for_gauge(fit.enlarge(grid, factor), req.gauge.sts, req.gauge.rows)
    # A phrase can take any amount of space between repeats; a picture motif can't.
    is_text = kind == "main" and isinstance(req.motif, TextMotif)
    max_padding = len(tile[0]) // 2 if is_text else fit.MAX_PADDING
    padding, stitches = fit.fit_repeat(target, len(tile[0]), max_padding)
    chart = fit.pad(tile, padding)
    width = len(chart[0])
    return Band(
        kind=kind,
        stitches=stitches,
        tile_width=width,
        repeats=stitches // width,
        chart=chart,
        catch_stitches=tuple(floats.float_catches(chart, req.float_limit)),
    )


def contrast(a: str, b: str) -> float:
    def luminance(hex_colour: str) -> float:
        channels = [int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def run(req: DesignRequest) -> DesignResult:
    counts = sizing.stitch_counts(req)
    main_grid = motifs.to_grid(req.motif)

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
    if contrast(*req.colours) < MIN_CONTRAST_WARNING:
        warnings.append("Your two colours are close in brightness, so the pattern may be hard to see.")
    catch_total = sum(len(b.catch_stitches) for b in bands)
    if catch_total:
        warnings.append(
            f"Catch the carried yarn at the {catch_total} marked chart stitches, "
            f"so no float is longer than {req.float_limit} stitches."
        )

    staged = [(stage, band) for (_, stage), band in zip(layout, bands, strict=True)]
    return DesignResult(
        counts=counts,
        bands=tuple(bands),
        increases=increases,
        instructions=pattern.write_pattern(req, counts, staged, increases),
        warnings=tuple(warnings),
        main_motif=tuple(aimotif.as_rows(main_grid)),
    )
