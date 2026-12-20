"""Turn the numbers into a written top-down round-yoke pattern a knitter can follow.

Lengths that depend on the wearer (body and sleeve length) are left to the knitter:
a top-down sweater can be tried on as you go.
"""

from __future__ import annotations

from collections.abc import Sequence

from .calculators import spread_evenly
from .models import Band, DesignRequest, IncreaseRound, Section, StitchCounts
from .styles import Edge, StyleSpec, with_neck

YOKE_DEPTH_SHARE = 0.21  # yoke depth as a share of the finished chest; check against a published pattern
FRILL_CM = 4
CROPPED_HINT = "For the cropped look, stop at about your waist."

# Typical needle (mm) for a stitch gauge per 10 cm. A starting point only: the swatch decides.
_NEEDLE_FOR_GAUGE = ((28, 2.75), (26, 3.0), (24, 3.25), (22, 3.75), (20, 4.5), (18, 5.0), (16, 5.5), (14, 6.5))


def _needle(sts: float) -> float:
    return min(_NEEDLE_FOR_GAUGE, key=lambda pair: abs(pair[0] - sts))[1]


def _rounds(cm: float, rows_per_10cm: float) -> int:
    return max(1, round(cm * rows_per_10cm / 10))


def _materials(req: DesignRequest) -> Section:
    needle = _needle(req.gauge.sts)
    return Section(
        "Materials",
        (
            f"Colour A (pattern): {req.colours[0]}. Colour B (background): {req.colours[1]}.",
            "Yarn that knits to the gauge below. Colour B is the main colour, so buy more of it.",
            f"A circular needle around {needle} mm for the body, and one about 0.5 mm smaller for the ribbing.",
            "Double-pointed needles or a long circular for the sleeves, a stitch marker and some waste yarn.",
        ),
    )


def _gauge(req: DesignRequest) -> Section:
    return Section(
        "Gauge",
        (
            f"{req.gauge.sts:g} stitches and {req.gauge.rows:g} rounds = 10 cm in stocking stitch, "
            "knitted in the round.",
            "Knit a swatch first. More stitches than this? Use a bigger needle. Fewer? Use a smaller one.",
        ),
    )


def _neck(req: DesignRequest, spec: StyleSpec, counts: StitchCounts) -> Section:
    rounds = _rounds(spec.neck_cm, req.gauge.rows)
    finish = {
        "rib": f"Work K1, P1 rib for {rounds} rounds ({spec.neck_cm:g} cm).",
        "mock": f"Work K1, P1 rib for {rounds} rounds ({spec.neck_cm:g} cm). This stands up as a mock neck.",
        "turtle": f"Work K1, P1 rib for {rounds} rounds ({spec.neck_cm:g} cm). It folds down in half when worn.",
        "rolled": f"Knit {rounds} rounds ({spec.neck_cm:g} cm) in stocking stitch. The edge rolls by itself.",
    }[spec.neck]
    return Section(
        "Neck",
        (
            f"With the smaller needle and colour B, cast on {counts.neck} stitches.",
            "Join to knit in the round, taking care not to twist the stitches. "
            "Place a marker for the start of the round.",
            finish,
            "Change to the bigger needle.",
        ),
    )


def _two_colour_help(req: DesignRequest) -> str:
    return (
        "New to two colours? Knit with both yarns, carrying the one you aren't using loosely across the back. "
        f"Where the chart marks a stitch, twist the carried yarn behind it once (a catch), so it never floats "
        f"more than {req.float_limit} stitches. "
        "Before you change colour, spread the stitches on your right needle so the strand isn't tight. "
        "Watch a stranded colourwork tutorial before you start."
    )


def _band_step(band: Band) -> str:
    rows = len(band.chart)
    name = "border" if band.kind == "border" else "main"
    step = (
        f"Work the {name} chart over {rows} rounds: repeat its {band.tile_width} stitches {band.repeats} times "
        "around. Start at the top row of the chart and work down one row per round, reading each row right to left."
    )
    if band.catch_stitches:
        step += " At each marked stitch, catch the carried yarn behind it so the float stays short."
    return step


def _yoke(
    req: DesignRequest,
    counts: StitchCounts,
    staged_bands: Sequence[tuple[int, Band]],
    increases: Sequence[IncreaseRound],
) -> Section:
    total_rounds = _rounds((req.chest_cm + req.ease_cm) * YOKE_DEPTH_SHARE, req.gauge.rows)
    chart_rounds = sum(len(band.chart) for _, band in staged_bands)
    gaps = len(increases) + 1  # plain knitting before each increase, and after the last one
    plain = max(1, (total_rounds - chart_rounds) // gaps)
    last = max(1, total_rounds - chart_rounds - plain * (gaps - 1))
    band_at = dict(staged_bands)

    steps: list[str] = []
    if req.level == "beginner":
        steps.append(_two_colour_help(req))
    for stage, inc in enumerate(increases, start=1):
        steps.append(f"Knit {plain} rounds in colour B.")
        how = spread_evenly({"current": inc.before, "change": inc.after - inc.before})["instructions"]
        steps.append(f"Increase round: {how}. You now have {inc.after} stitches.")
        if stage in band_at:
            steps.append(_band_step(band_at[stage]))
    depth_cm = total_rounds * 10 / req.gauge.rows
    steps.append(f"Knit {last} rounds in colour B. The yoke should now be about {depth_cm:.0f} cm deep.")
    steps.append(
        f"Check: you have {counts.yoke_end} stitches. Try it on; knit a few more plain rounds if it feels short."
    )
    return Section("Yoke", tuple(steps))


def _divide(counts: StitchCounts) -> Section:
    half = (counts.yoke_end - 2 * counts.sleeve_on_hold) // 2
    return Section(
        "Divide for body and sleeves",
        (
            f"Knit {half} stitches (back). Put the next {counts.sleeve_on_hold} stitches on waste yarn (sleeve). "
            f"Cast on {counts.underarm} stitches (underarm).",
            f"Knit {half} stitches (front). Put the next {counts.sleeve_on_hold} stitches on waste yarn (sleeve). "
            f"Cast on {counts.underarm} stitches (underarm).",
            f"You now have {counts.body} stitches for the body.",
        ),
    )


def _edge(edge: Edge, cm: float, stitches: int, req: DesignRequest, what: str) -> tuple[str, ...]:
    """How a body or sleeve ends: rib, a frill, or a rolled edge."""
    if edge == "frill":
        return (
            f"Knit until the {what} is as long as you want it, not counting the frill.",
            f"Frill: (K1, M1) all the way round, doubling to {stitches * 2} stitches.",
            f"Knit {_rounds(FRILL_CM, req.gauge.rows)} rounds ({FRILL_CM} cm). The extra stitches make it ruffle.",
            "Bind off loosely.",
        )
    if edge == "rolled":
        return (
            f"Knit until the {what} is as long as you want it, then knit {_rounds(cm, req.gauge.rows)} more rounds "
            f"({cm:g} cm). This edge rolls up by itself.",
            "Bind off loosely.",
        )
    return (
        f"Knit until the {what} is {cm:g} cm shorter than you want it.",
        f"Change to the smaller needle and work K1, P1 rib for {_rounds(cm, req.gauge.rows)} rounds.",
        "Bind off loosely in rib.",
    )


def _body(req: DesignRequest, spec: StyleSpec, counts: StitchCounts) -> Section:
    steps = [f"Knit all {counts.body} stitches in colour B."]
    if spec.cropped:
        steps.append(CROPPED_HINT)
    steps += _edge(spec.hem, spec.hem_cm, counts.body, req, "body")
    return Section("Body", tuple(steps))


def _sleeves(req: DesignRequest, spec: StyleSpec, counts: StitchCounts) -> Section:
    start = (
        f"Put the {counts.sleeve_on_hold} held stitches back on the needle and pick up {counts.underarm} stitches "
        f"along the underarm cast-on: {counts.upper_sleeve} stitches. "
        "Place a marker at the middle of the underarm."
    )
    if spec.sleeve == "balloon":
        gather = spread_evenly({"current": counts.upper_sleeve, "change": counts.wrist - counts.upper_sleeve})
        shaping: tuple[str, ...] = (
            f"Knit straight, with no decreases, until the sleeve is {spec.cuff_cm:g} cm shorter than you want it. "
            "This makes the balloon.",
            f"Gathering round: {gather['instructions']}. You now have {counts.wrist} stitches.",
        )
    else:
        decrease_rounds = (counts.upper_sleeve - counts.wrist) // 2
        shaping = (
            f"Knit in the round. Spread {decrease_rounds} decrease rounds evenly along the sleeve "
            "(K1, K2tog, knit to 3 before the marker, SSK, K1) until "
            f"{counts.wrist} stitches remain.",
        )
    if spec.sleeve == "balloon" and spec.cuff == "rib":
        cuff: tuple[str, ...] = (
            f"Change to smaller needles and work K1, P1 rib for {_rounds(spec.cuff_cm, req.gauge.rows)} rounds.",
            "Bind off loosely in rib.",
        )
    else:
        cuff = _edge(spec.cuff, spec.cuff_cm, counts.wrist, req, "sleeve")
    return Section("Sleeves (make 2)", (start, *shaping, *cuff))


def _finishing() -> Section:
    return Section(
        "Finishing",
        (
            "Close any small gaps at the underarms with the yarn tails.",
            "Weave in all ends on the inside.",
            "Wash gently and lay flat to dry. This evens out the colourwork stitches.",
        ),
    )


def write_pattern(
    req: DesignRequest,
    counts: StitchCounts,
    staged_bands: Sequence[tuple[int, Band]],
    increases: Sequence[IncreaseRound],
) -> tuple[Section, ...]:
    """staged_bands: (increase-round number after which the band is knitted, band), from the neck down."""
    spec = with_neck(req.style, req.neck)
    return (
        _materials(req),
        _gauge(req),
        _neck(req, spec, counts),
        _yoke(req, counts, staged_bands, increases),
        _divide(counts),
        _body(req, spec, counts),
        _sleeves(req, spec, counts),
        _finishing(),
    )
