"""Written pattern for the flat, drop-shoulder pullover: four pieces, duplicate-stitch design, sewn up."""

from __future__ import annotations

from .drop import BUTTON_TAB_ROWS, PLACEMENTS, DesignLayer, DropRequest, MotifPlace, PieceCounts
from .models import Grid, Section
from .pattern import _needle


def _cm(rows_or_sts: int, per_10cm: float) -> str:
    return f"{rows_or_sts / per_10cm * 10:.1f} cm"


def _materials(req: DropRequest, c: PieceCounts, layers: tuple[DesignLayer, ...] = ()) -> Section:
    needle = _needle(req.gauge.sts)
    buttons = ("2 small buttons for the shoulder opening.",) if c.neck.shoulder_opening else ()
    extra_colours: list[str] = []
    seen = {req.colours[0].lower()}
    for layer in layers[1:]:
        if layer.colour.lower() not in seen:
            seen.add(layer.colour.lower())
            extra_colours.append(layer.colour)
    accent_line = (
        (f"Additional accent colours for extra designs: {', '.join(extra_colours)}.",) if extra_colours else ()
    )
    return Section(
        "Materials",
        (
            f"Colour A (design): {req.colours[0]}. Colour B (main): {req.colours[1]}.",
            *accent_line,
            "Colour B knits the whole sweater. Colour A is only used to embroider the design, so you need far less.",
            f"Straight needles (or a circular used flat) around {needle} mm, "
            "and a pair about 0.5 mm smaller for the rib.",
            "A short circular needle in the smaller size for the neckband, stitch markers and a blunt tapestry needle.",
            *buttons,
        ),
    )


def _gauge(req: DropRequest) -> Section:
    return Section(
        "Gauge",
        (
            f"{req.gauge.sts:g} stitches and {req.gauge.rows:g} rows = 10 cm in stocking stitch, knitted flat.",
            "Knit a swatch first. More stitches than this? Use a bigger needle. Fewer? Use a smaller one.",
        ),
    )


def _start(c: PieceCounts, req: DropRequest) -> list[str]:
    return [
        f"With the smaller needles and colour B, cast on {c.cast_on} stitches.",
        f"Work K1, P1 rib for {c.hem_rows} rows ({_cm(c.hem_rows, req.gauge.rows)}).",
        "Change to the bigger needles and work stocking stitch: knit the right-side rows, purl the wrong-side rows.",
        f"On row {c.armhole_marker_row} (counting from the cast-on), place a marker at each edge. "
        "The sleeves are sewn on between these markers.",
    ]


def _boat_top(c: PieceCounts, req: DropRequest) -> list[str]:
    start = c.length_rows - c.neck.band_rows
    return [
        f"Work straight to row {start}.",
        f"Change to the smaller needles and work K1, P1 rib for {c.neck.band_rows} rows. Bind off in rib.",
    ]


def _back(c: PieceCounts, req: DropRequest) -> Section:
    n = c.neck
    steps = _start(c, req)
    if req.neckline == "boat":
        steps += _boat_top(c, req)
    else:
        start = c.length_rows - n.back_depth_rows
        steps += [
            f"Work straight to row {start}.",
            f"Back neck: knit {c.shoulder + n.back_side_decreases} stitches, bind off the middle {n.back_bind_off}, "
            "knit to the end. Work each side on its own from now on.",
        ]
        if n.back_side_decreases:
            steps.append(
                f"Decrease 1 stitch at the neck edge on the next {n.back_side_decreases} right-side rows, "
                f"leaving {c.shoulder} stitches."
            )
        steps.append(f"Work straight to row {c.length_rows} and bind off. Repeat for the other side.")
    return Section("Back", tuple(steps))


def _front(c: PieceCounts, req: DropRequest) -> Section:
    n = c.neck
    steps = _start(c, req)
    start = c.length_rows - n.front_depth_rows
    if req.neckline == "boat":
        steps += _boat_top(c, req)
    elif req.neckline == "v":
        half = c.cast_on // 2
        steps += [
            f"Work straight to row {start}.",
            f"V-neck: knit {half} stitches, put the other {half} on waste yarn. Work this side on its own.",
            f"Decrease 1 stitch at the neck edge every {n.decrease_every} rows, {n.side_decreases} times, "
            f"leaving {c.shoulder} stitches.",
            f"Work straight to row {c.length_rows} (the same length as the back) and bind off.",
            "Put the held stitches back on the needle and work the other side the same way, mirrored.",
        ]
    elif req.neckline == "square":
        steps += [
            f"Work straight to row {start}.",
            f"Square neck: knit {c.shoulder}, bind off the middle {n.centre_bind_off}, knit to the end.",
            f"Work each side straight to row {c.length_rows} and bind off the {c.shoulder} shoulder stitches.",
        ]
    else:
        steps += [
            f"Work straight to row {start}.",
            f"Front neck: knit {c.shoulder + n.side_decreases}, bind off the middle {n.centre_bind_off}, "
            "knit to the end. Work each side on its own from now on.",
            f"Decrease 1 stitch at the neck edge on every right-side row, {n.side_decreases} times, "
            f"leaving {c.shoulder} stitches.",
            f"Work straight to row {c.length_rows} (the same length as the back) and bind off. "
            "Repeat for the other side.",
        ]
    return Section("Front", tuple(steps))


def _sleeves(c: PieceCounts, req: DropRequest) -> Section:
    steps = [
        f"With the smaller needles and colour B, cast on {c.sleeve_cast_on} stitches.",
        f"Work K1, P1 rib for {c.cuff_rows} rows. Change to the bigger needles and work stocking stitch.",
    ]
    if c.sleeve_increases:
        steps.append(
            f"Increase 1 stitch at each end (K1, M1, knit to the last stitch, M1, K1) every {c.sleeve_increase_every} "
            f"rows, {c.sleeve_increases} times. You now have {c.sleeve_top} stitches."
        )
    steps.append(f"Work straight to row {c.sleeve_rows} ({_cm(c.sleeve_rows, req.gauge.rows)}). Bind off loosely.")
    return Section("Sleeves (make 2)", tuple(steps))


def _placement_step(placement: str, places: tuple[MotifPlace, ...], chart: Grid, colour: str | None = None) -> str:
    h, w = len(chart), len(chart[0])
    first = places[0]
    where = PLACEMENTS[placement]
    colour_note = f" in {colour}" if colour else ""
    if len(places) == 1:
        piece = "each sleeve" if first.piece == "sleeve" else f"the {first.piece}"
        return (
            f"{where}{colour_note} ({w} sts x {h} rows): on {piece}, the bottom row of the chart sits on row "
            f"{first.row}, and its right-hand stitch is {first.stitch + 1} stitches in from the right edge."
        )
    return (
        f"{where}{colour_note} ({w} sts x {h} rows): {len(places)} motifs in all. The placement picture in the app "
        f"shows where each one goes; the first starts on row {first.row}, {first.stitch + 1} stitches in from the "
        "right edge."
    )


def _design(
    req: DropRequest,
    c: PieceCounts,
    places: tuple[MotifPlace, ...],
    chart: Grid,
    layers: tuple[DesignLayer, ...] = (),
) -> Section:
    steps = [
        "Add the design before sewing up, with the pieces flat and the right side facing you.",
        "Duplicate stitch: with colour A on the tapestry needle, cover each knitted V that is filled on the chart. "
        "Bring the needle up at the bottom of the V, pass it behind the two legs of the stitch above, and go back "
        "down where you came up. Keep it as loose as the knitting.",
    ]
    if len(layers) <= 1:
        h, w = len(chart), len(chart[0])
        first = places[0]
        steps.append(f"The chart is {w} stitches wide and {h} rows tall.")
        where = PLACEMENTS[req.placement]
        if len(places) == 1:
            piece = "each sleeve" if first.piece == "sleeve" else f"the {first.piece}"
            steps.append(
                f"{where}: on {piece}, the bottom row of the chart sits on row {first.row}, and its right-hand stitch "
                f"is {first.stitch + 1} stitches in from the right edge."
            )
        else:
            steps.append(
                f"{where}: {len(places)} motifs in all. The placement picture in the app shows where each one goes; "
                f"the first starts on row {first.row}, {first.stitch + 1} stitches in from the right edge."
            )
    else:
        for idx, layer in enumerate(layers, start=1):
            where = _placement_step(layer.placement, layer.places, layer.motif_chart, layer.colour)
            steps.append(f"Design {idx}: {where}")
    if req.level == "beginner":
        steps.append("New to duplicate stitch? Practise on your swatch first. It's slow at first and fast after a few.")
    return Section("Add your design", tuple(steps))


def _band(req: DropRequest, c: PieceCounts) -> str:
    n = c.neck
    flat = n.shoulder_opening  # with a shoulder opening the band is knitted back and forth, not in rounds
    where = "the open left shoulder" if flat else "a shoulder seam"
    rib = "K1, P1 rib back and forth" if flat else "K1, P1 rib in rounds"
    unit, each = ("rows", "every right-side row") if flat else ("rounds", "every round")
    needle = "smaller needle" if flat else "short circular needle"
    pick = (
        f"With the {needle} and colour B, pick up and knit {n.band_pickup} stitches around the neck, "
        f"starting at {where}"
    )
    return {
        "crew": f"{pick}. Work {rib} for {n.band_rows} {unit} and bind off loosely in rib.",
        "scoop": f"{pick}. Work {rib} for {n.band_rows} {unit} and bind off loosely in rib.",
        "mock": f"{pick}. Work {rib} for {n.band_rows} {unit}, so it stands up, and bind off loosely.",
        "turtle": f"{pick}. Work {rib} for {n.band_rows} {unit} and bind off loosely. It folds down in half when worn.",
        "v": f"{pick}, with 1 stitch exactly at the point of the V. Mark that stitch. Work {rib}, keeping the marked "
        f"stitch a knit stitch; {each}, slip the stitch before the marked one and the marked one together "
        f"knitwise, knit 1, and pass the 2 slipped stitches over. Work {n.band_rows} {unit} and bind off in rib.",
        "square": f"{pick}, and place a marker at each of the 4 corners. Work {rib}, knitting 2 together on each side "
        f"of every corner marker {each}. Work {n.band_rows} {unit} and bind off in rib.",
    }[req.neckline]


def _finishing(req: DropRequest, c: PieceCounts) -> Section:
    n = c.neck
    steps = ["Block all four pieces to the measurements and let them dry."]
    if req.neckline == "boat":
        steps.append(
            f"Sew the shoulder seams over the outer {c.shoulder} stitches only. "
            f"Leave the middle {n.width} stitches open for the neck."
        )
    elif n.shoulder_opening:
        steps += [
            "Sew the right shoulder seam only. The left shoulder stays open with buttons, so the neck goes over "
            "the head easily.",
            _band(req, c),
            f"Button tab: along the front left shoulder and the end of the neckband, pick up {c.shoulder + 2} "
            f"stitches. Work K1, P1 rib for {BUTTON_TAB_ROWS} rows; on row 3, make 2 buttonholes (yarn over, K2tog), "
            "evenly spaced. Bind off. Lay the tab over the back shoulder and sew 2 buttons on to match.",
        ]
    else:
        steps += ["Sew the shoulder seams.", _band(req, c)]
    steps += [
        "Sew the top of each sleeve to the body between the armhole markers, with the middle of the sleeve top "
        "at the shoulder seam.",
        "Sew each side seam and sleeve seam in one go, from the cuff to the hem.",
        "Weave in all the ends and your sweater is done.",
    ]
    return Section("Finishing", tuple(steps))


def write_pattern(
    req: DropRequest,
    c: PieceCounts,
    places: tuple[MotifPlace, ...],
    chart: Grid,
    layers: tuple[DesignLayer, ...] = (),
) -> tuple[Section, ...]:
    return (
        _materials(req, c, layers),
        _gauge(req),
        _back(c, req),
        _front(c, req),
        _sleeves(c, req),
        _design(req, c, places, chart, layers),
        _finishing(req, c),
    )
