"""A drop-shoulder pullover knitted flat in four pieces (back, front, two sleeves) and sewn together.

Flat pieces allow many necklines (the front neck is shaped on one piece) and let the design go anywhere
on the sweater: the motif is added afterwards in duplicate stitch (embroidered over knitted stitches),
so there are no floats to manage. The shoulder line drops off the shoulder, so each sleeve top is
twice the armhole depth and is sewn straight onto the body between two markers.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from math import floor
from typing import Any, Literal

from . import aimotif, fit, motifs, sizes
from .api import contrast
from .models import (
    HEX_COLOUR,
    LEVELS,
    SCALE_FACTOR,
    Gauge,
    Grid,
    Level,
    Motif,
    Scale,
    Section,
    TextMotif,
    _motif,
    _number,
)

Placement = Literal["chest", "centre", "back", "sleeve", "hem", "scattered"]
PLACEMENTS: dict[str, str] = {
    "chest": "Small motif on the left chest",
    "centre": "One big motif in the middle of the front",
    "back": "One big motif high on the back",
    "sleeve": "A motif near the top of each sleeve",
    "hem": "A row of motifs just above the front and back rib",
    "scattered": "Motifs scattered over the front",
}


@dataclass(frozen=True)
class NeckSpec:
    label: str
    width_share: float  # neck width as a share of the cross back (shoulder to shoulder)
    depth_cm: float  # front neck depth for an adult; scaled down for smaller sizes
    band_cm: float  # neckband (or collar) height for an adult
    groups: tuple[str, ...]  # who it is offered to


NECKLINES: dict[str, NeckSpec] = {
    "crew": NeckSpec("Crew neck", 0.45, 7, 2.5, ("women", "men", "kids")),
    "scoop": NeckSpec("Scoop neck", 0.55, 12, 2, ("women",)),
    "v": NeckSpec("V-neck", 0.45, 18, 2.5, ("women", "men", "kids")),
    "square": NeckSpec("Square neck", 0.55, 10, 2.5, ("women", "kids")),
    "boat": NeckSpec("Boat neck", 0.62, 0, 3, ("women", "kids")),
    "mock": NeckSpec("Mock neck", 0.45, 7, 6, ("women", "men", "kids")),
    "turtle": NeckSpec("Turtleneck", 0.45, 7, 18, ("women", "men", "kids")),
}

ADULT_CROSS_BACK = 40.0  # lengths that suit an adult are scaled by cross back / this
BACK_NECK_CM = 2.0
HEM_CM = {"adult": 5.0, "kids": 3.0}
ARM_EASE_CM = {"adult": 8.0, "kids": 5.0}  # room in the sleeve top on top of the upper arm
WRIST_SHARE = 0.20  # cuff as a share of the body circumference, as on the round yoke
STRAIGHT_TOP_CM = 4.0  # sleeve knitted straight for this long after the last increase
MOTIF_GAP_STS = 3
RIB_STRETCH = 1.5  # a K1, P1 neckband stretches at least this much to go over the head
KIDS_NECK_WIDER = 1.25  # children's heads are big for their shoulders
BUTTON_TAB_ROWS = 5
MAX_EXTRA_DESIGNS = 4


@dataclass(frozen=True)
class Measurements:
    """Actual body measurements in cm. Missing ones come from the standard size chart."""

    chest: float
    length: float
    cross_back: float
    upper_arm: float
    armhole_depth: float
    arm_length: float  # shoulder point to wrist
    wrist: float | None  # None: the cuff is a share of the body


CUSTOM_FIELDS: dict[str, tuple[float, float]] = {
    "length_cm": (25, 90),
    "cross_back_cm": (15, 60),
    "upper_arm_cm": (12, 60),
    "armhole_cm": (7, 35),
    "arm_length_cm": (12, 75),
    "wrist_cm": (8, 25),
}


@dataclass(frozen=True)
class ExtraDesign:
    motif: Motif
    scale: Scale
    placement: Placement
    colour: str | None = None


@dataclass(frozen=True)
class DropRequest:
    group: sizes.Group
    size: str | None
    body: Measurements
    ease_cm: float
    gauge: Gauge
    colours: tuple[str, str]
    motif: Motif
    scale: Scale
    level: Level
    neckline: str
    placement: Placement
    extras: tuple[ExtraDesign, ...] = ()

    @property
    def is_kids(self) -> bool:
        return self.group == "kids"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DropRequest:
        group = data.get("group")
        if group not in sizes.CHARTS:
            raise ValueError("group must be women, men or kids")
        size_key = data.get("size")
        if size_key is not None:
            base = sizes.find(group, size_key)
            chest = _number(data, "chest_cm", 38, 165) if "chest_cm" in data else base.chest
        else:
            chest = _number(data, "chest_cm", 38, 165)
            base = sizes.nearest(group, chest)

        custom = data.get("measurements") or {}
        if not isinstance(custom, dict):
            raise ValueError("measurements must be an object of cm values")
        unknown = set(custom) - set(CUSTOM_FIELDS)
        if unknown:
            raise ValueError(f"unknown measurements: {', '.join(sorted(unknown))}. Use: {', '.join(CUSTOM_FIELDS)}")

        def given(key: str, default: float) -> float:
            low, high = CUSTOM_FIELDS[key]
            return _number(custom, key, low, high, label=f"measurements.{key}") if key in custom else default

        body = Measurements(
            chest=chest,
            length=given("length_cm", base.length),
            cross_back=given("cross_back_cm", base.cross_back),
            upper_arm=given("upper_arm_cm", base.upper_arm),
            armhole_depth=given("armhole_cm", base.armhole_depth),
            arm_length=given("arm_length_cm", base.arm_length),
            wrist=given("wrist_cm", 0) or None,
        )

        gauge_raw = data.get("gauge")
        if not isinstance(gauge_raw, dict):
            raise ValueError('gauge must be an object like {"sts": 22, "rows": 30}')
        gauge = Gauge(
            _number(gauge_raw, "sts", 10, 40, label="gauge.sts"), _number(gauge_raw, "rows", 10, 50, label="gauge.rows")
        )

        colours = data.get("colours")
        if (
            not isinstance(colours, list)
            or len(colours) != 2
            or not all(isinstance(c, str) and HEX_COLOUR.match(c) for c in colours)
        ):
            raise ValueError('colours must be exactly 2 hex colours like "#1F3A5F"')
        if colours[0].lower() == colours[1].lower():
            raise ValueError("the two colours must be different")

        scale = data.get("scale")
        if scale not in SCALE_FACTOR:
            raise ValueError("scale must be S, M or L")
        level = data.get("level")
        if level not in LEVELS:
            raise ValueError("level must be beginner, intermediate or expert")
        motif = _motif(data.get("motif"))
        if isinstance(motif, tuple) and not LEVELS[level].custom:
            raise ValueError("drawing or uploading your own motif is for expert level.")

        neckline = data.get("neckline")
        if neckline not in NECKLINES:
            raise ValueError(f"neckline must be one of: {', '.join(NECKLINES)}")
        if group not in NECKLINES[neckline].groups:
            offered = [k for k, n in NECKLINES.items() if group in n.groups]
            raise ValueError(f"{NECKLINES[neckline].label} isn't offered for {group}. Choose: {', '.join(offered)}")
        placement = data.get("placement")
        if placement not in PLACEMENTS:
            raise ValueError(f"placement must be one of: {', '.join(PLACEMENTS)}")

        extras_raw = data.get("extras") or []
        if not isinstance(extras_raw, list) or len(extras_raw) > MAX_EXTRA_DESIGNS:
            raise ValueError(f"extras must be a list of at most {MAX_EXTRA_DESIGNS} additional designs")
        extras: list[ExtraDesign] = []
        used_placements = {placement}
        for idx, item in enumerate(extras_raw):
            if not isinstance(item, dict):
                raise ValueError(f"extras[{idx}] must be an object with motif, scale and placement")
            ex_scale = item.get("scale", scale)
            if ex_scale not in SCALE_FACTOR:
                raise ValueError(f"extras[{idx}].scale must be S, M or L")
            ex_motif = _motif(item.get("motif"))
            if isinstance(ex_motif, tuple) and not LEVELS[level].custom:
                raise ValueError("drawing or uploading your own motif is for expert level.")
            ex_place = item.get("placement")
            if ex_place not in PLACEMENTS:
                raise ValueError(f"extras[{idx}].placement must be one of: {', '.join(PLACEMENTS)}")
            if ex_place in used_placements:
                raise ValueError(f"you already have a design on {ex_place}. Choose another place.")
            used_placements.add(ex_place)
            ex_colour = item.get("colour")
            if ex_colour is not None:
                if not isinstance(ex_colour, str) or not HEX_COLOUR.match(ex_colour):
                    raise ValueError(f'extras[{idx}].colour must be a hex colour like "#1F3A5F"')
                if ex_colour.lower() == colours[1].lower():
                    raise ValueError(f"extras[{idx}].colour must be different from the main sweater colour")
            extras.append(ExtraDesign(ex_motif, ex_scale, ex_place, ex_colour))

        return cls(
            group,
            size_key,
            body,
            _number(data, "ease_cm", 0, 40),
            gauge,
            (colours[0], colours[1]),
            motif,
            scale,
            level,
            neckline,
            placement,
            tuple(extras),
        )


@dataclass(frozen=True)
class NeckShaping:
    width: int  # stitches across the neck opening
    front_depth_rows: int
    centre_bind_off: int  # front: stitches bound off in the middle (0 for a V-neck and a boat neck)
    side_decreases: int  # front: decreases at each neck edge after that
    decrease_every: int  # rows between neck decreases
    back_depth_rows: int
    back_bind_off: int
    back_side_decreases: int
    band_rows: int
    band_pickup: int  # stitches picked up around the neck for the band (0 for a boat neck)
    shoulder_opening: bool = False  # neck too small for the head: left shoulder buttons open


@dataclass(frozen=True)
class PieceCounts:
    cast_on: int  # back and front each
    hem_rows: int
    length_rows: int  # whole piece, cast-on to shoulder
    armhole_marker_row: int  # place a marker at each edge on this row (counted from the cast-on)
    shoulder: int  # stitches in each shoulder
    neck: NeckShaping
    sleeve_cast_on: int
    sleeve_top: int
    sleeve_rows: int
    cuff_rows: int
    sleeve_increase_every: int
    sleeve_increases: int  # increase rows (each adds one stitch at each end)


@dataclass(frozen=True)
class MotifPlace:
    piece: Literal["front", "back", "sleeve"]
    row: int  # piece row of the motif's bottom row, counted from the cast-on
    stitch: int  # piece stitch of the motif's right-hand column, counted from the right edge (right side facing)


@dataclass(frozen=True)
class DesignLayer:
    placement: Placement
    colour: str
    motif_chart: Grid
    places: tuple[MotifPlace, ...]
    duplicate_stitches: int
    main_motif: tuple[str, ...]


@dataclass(frozen=True)
class DropResult:
    garment: Literal["drop"]
    counts: PieceCounts
    finished_cm: dict[str, float]
    motif_chart: Grid  # the motif as stitched, after scaling and gauge stretch
    places: tuple[MotifPlace, ...]
    duplicate_stitches: int
    instructions: tuple[Section, ...]
    warnings: tuple[str, ...]
    main_motif: tuple[str, ...]
    layers: tuple[DesignLayer, ...] = ()


def _sts(cm: float, g: Gauge) -> int:
    return round(cm * g.sts / 10)


def _rows(cm: float, g: Gauge) -> int:
    return max(1, round(cm * g.rows / 10))


def _even(n: float) -> int:
    return 2 * round(n / 2)


def _scale(req: DropRequest) -> float:
    return min(1.0, req.body.cross_back / ADULT_CROSS_BACK)


def _neck(req: DropRequest, panel: int) -> NeckShaping:
    spec = NECKLINES[req.neckline]
    g, k = req.gauge, _scale(req)
    share = spec.width_share * (KIDS_NECK_WIDER if req.is_kids else 1)
    width = min(_even(_sts(share * req.body.cross_back, g)), panel - 8)
    band_rows = _rows(max(1.5, spec.band_cm * k), g)
    if req.neckline == "boat":
        return NeckShaping(width, 0, 0, 0, 0, 0, 0, 0, band_rows, 0)

    depth_rows = _rows(spec.depth_cm * k, g)
    back_rows = _rows(BACK_NECK_CM * k, g)
    back_dec = min(2, back_rows // 2)
    if req.neckline == "v":
        side, bind = width // 2, 0
        every = max(2, depth_rows // side)
        if side * every > depth_rows + every:
            raise ValueError("the V-neck is too shallow for its width at this gauge")
    elif req.neckline == "square":
        side, bind, every = 0, width, 0
    else:  # crew, scoop, mock, turtle: bind off the middle, then curve each side
        side = min(round(width * 0.25), depth_rows // 2)
        bind, every = width - 2 * side, 2
    back_bind = width - 2 * back_dec
    # Pick up 1 stitch per bound-off stitch and 3 stitches for every 4 rows along shaped edges.
    pickup = _even(bind + back_bind + 0.75 * (2 * depth_rows + 2 * back_rows))
    if req.neckline == "v":
        pickup += 1  # an odd count puts one stitch exactly at the point of the V
    return NeckShaping(width, depth_rows, bind, side, every, back_rows, back_bind, back_dec, band_rows, pickup)


def piece_counts(req: DropRequest) -> PieceCounts:
    g, body = req.gauge, req.body
    size = "kids" if req.is_kids else "adult"
    panel = _even(_sts((body.chest + req.ease_cm) / 2, g))
    neck = _neck(req, panel)
    base = sizes.find(req.group, req.size) if req.size else sizes.nearest(req.group, body.chest)
    opening_cm = neck.band_pickup / g.sts * 10
    if neck.band_pickup and opening_cm * RIB_STRETCH < sizes.head(req.group, base):
        neck = replace(neck, shoulder_opening=True)
    length_rows = _rows(body.length, g)
    hem_rows = _rows(HEM_CM[size], g)
    k = _scale(req)
    armhole_cm = max(body.armhole_depth + 2 * k, (body.upper_arm + ARM_EASE_CM[size]) / 2)
    armhole_rows = _rows(armhole_cm, g)
    if armhole_rows + hem_rows >= length_rows - neck.front_depth_rows // 2:
        raise ValueError("the sweater is too short for that armhole depth: make it longer")

    wrist_cm = body.wrist + 3 if body.wrist else WRIST_SHARE * (body.chest + req.ease_cm)
    sleeve_cast_on = _even(_sts(wrist_cm, g))
    sleeve_top = _even(_sts(2 * armhole_cm, g))
    if sleeve_cast_on > sleeve_top:
        raise ValueError("the cuff is wider than the top of the sleeve: check the wrist measurement")
    drop_cm = max(0.0, ((body.chest + req.ease_cm) / 2 - body.cross_back) / 2)
    sleeve_cm = body.arm_length - drop_cm
    sleeve_rows = _rows(sleeve_cm, g)
    cuff_rows = hem_rows
    increases = max(0, (sleeve_top - sleeve_cast_on) // 2)
    room = sleeve_rows - cuff_rows - _rows(STRAIGHT_TOP_CM * k, g)
    every = floor(room / increases) if increases else 0
    if increases and every < 2:
        raise ValueError("the sleeve is too short to widen that much: add arm length or reduce ease")
    return PieceCounts(
        cast_on=panel,
        hem_rows=hem_rows,
        length_rows=length_rows,
        armhole_marker_row=length_rows - armhole_rows,
        shoulder=(panel - neck.width) // 2,
        neck=neck,
        sleeve_cast_on=sleeve_cast_on,
        sleeve_top=sleeve_cast_on + 2 * increases,
        sleeve_rows=sleeve_rows,
        cuff_rows=cuff_rows,
        sleeve_increase_every=every,
        sleeve_increases=increases,
    )


def _motif_chart_for(motif: Motif, scale: Scale, gauge: Gauge) -> Grid:
    grid = motifs.to_grid(motif)
    return fit.stretch_for_gauge(fit.enlarge(grid, SCALE_FACTOR[scale]), gauge.sts, gauge.rows)


def _motif_chart(req: DropRequest) -> Grid:
    return _motif_chart_for(req.motif, req.scale, req.gauge)


def _place_for(placement: Placement, g: Gauge, c: PieceCounts, chart: Grid) -> tuple[MotifPlace, ...]:
    h, w = len(chart), len(chart[0])
    neck_start = c.length_rows - c.neck.front_depth_rows
    body_top = neck_start - _rows(3, g)  # keep clear of the neckband
    lowest = c.hem_rows + _rows(2, g)

    def need(fits: bool, where: str) -> None:
        if not fits:
            raise ValueError(f"the motif is too big for {where}. Pick size S, a shorter phrase or another place.")

    if placement == "chest":
        need(w <= c.cast_on * 0.4 and h <= body_top - lowest, "the chest")
        right = round(c.cast_on * 0.25 - w / 2)
        return (MotifPlace("front", body_top - h, max(2, right)),)
    if placement == "centre":
        need(w <= c.cast_on - 6 and h <= body_top - lowest, "the front")
        centre_row = c.armhole_marker_row + (body_top - c.armhole_marker_row) // 4
        row = min(max(lowest, centre_row - h // 2), body_top - h)
        return (MotifPlace("front", row, (c.cast_on - w) // 2),)
    if placement == "back":
        top = c.length_rows - c.neck.back_depth_rows - _rows(5, g)
        need(w <= c.cast_on - 6 and h <= top - lowest, "the back")
        return (MotifPlace("back", top - h, (c.cast_on - w) // 2),)
    if placement == "sleeve":
        top = c.sleeve_rows - _rows(4, g)
        width_there = c.sleeve_top - 6
        need(w <= width_there and h <= top - c.cuff_rows, "the sleeve")
        return (MotifPlace("sleeve", top - h, (c.sleeve_top - w) // 2),)
    if placement == "hem":
        count = (c.cast_on - 4 + MOTIF_GAP_STS) // (w + MOTIF_GAP_STS)  # 2-stitch margin at each edge
        need(h <= c.armhole_marker_row - lowest and count >= 1, "the hem")
        used = count * w + (count - 1) * MOTIF_GAP_STS
        start = (c.cast_on - used) // 2
        return tuple(
            MotifPlace(piece, lowest, start + i * (w + MOTIF_GAP_STS))
            for piece in ("front", "back")
            for i in range(count)
        )
    # scattered: a brick pattern of motifs, each with a motif-sized gap around it
    step_x, step_y = 2 * w, 2 * h
    need(2 * w <= c.cast_on and 2 * h <= body_top - lowest, "scattering")
    places = []
    for r, row in enumerate(range(lowest, body_top - h + 1, step_y)):
        offset = w if r % 2 else 0
        for col in range(offset + w // 2, c.cast_on - w + 1, step_x):
            places.append(MotifPlace("front", row, col))
    need(len(places) >= 2, "scattering")
    return tuple(places)


def _place(req: DropRequest, c: PieceCounts, chart: Grid) -> tuple[MotifPlace, ...]:
    return _place_for(req.placement, req.gauge, c, chart)


def _check_overlaps(layers: list[DesignLayer]) -> None:
    boxes: list[tuple[Placement, str, int, int, int, int]] = []
    for layer in layers:
        h, w = len(layer.motif_chart), len(layer.motif_chart[0])
        for p in layer.places:
            r0, r1 = p.row, p.row + h
            c0, c1 = p.stitch, p.stitch + w
            for prev_place, prev_piece, pr0, pr1, pc0, pc1 in boxes:
                if prev_piece == p.piece and r0 < pr1 and pr0 < r1 and c0 < pc1 and pc0 < c1:
                    raise ValueError(
                        f"the {prev_place} and {layer.placement} designs overlap on the {p.piece}. "
                        "Try a smaller scale or different places."
                    )
            boxes.append((layer.placement, p.piece, r0, r1, c0, c1))


def run_drop(req: DropRequest) -> DropResult:
    from .drop_pattern import write_pattern  # the pattern text needs the counts above

    counts = piece_counts(req)
    specs = [(req.motif, req.scale, req.placement, req.colours[0])] + [
        (ex.motif, ex.scale, ex.placement, ex.colour or req.colours[0]) for ex in req.extras
    ]
    layers: list[DesignLayer] = []
    warnings: list[str] = []
    seen_low_contrast: set[str] = set()

    for motif_item, scale_item, placement_item, colour_item in specs:
        chart_item = _motif_chart_for(motif_item, scale_item, req.gauge)
        places_item = _place_for(placement_item, req.gauge, counts, chart_item)
        per_motif = sum(map(sum, chart_item))
        copies = len(places_item) * (2 if placement_item == "sleeve" else 1)
        dup_sts = per_motif * copies
        layers.append(
            DesignLayer(
                placement=placement_item,
                colour=colour_item,
                motif_chart=chart_item,
                places=places_item,
                duplicate_stitches=dup_sts,
                main_motif=tuple(aimotif.as_rows(motifs.to_grid(motif_item))),
            )
        )
        if colour_item.lower() not in seen_low_contrast and contrast(colour_item, req.colours[1]) < 3.0:
            seen_low_contrast.add(colour_item.lower())
            warnings.append("Your two colours are close in brightness, so the design may be hard to see.")
        if isinstance(motif_item, TextMotif) and placement_item in ("hem", "scattered"):
            warnings.append(
                "A phrase repeated many times can be hard to read. One phrase on the centre or back reads best."
            )

    _check_overlaps(layers)

    primary = layers[0]
    total_dup = sum(layer.duplicate_stitches for layer in layers)
    if total_dup > 3000:
        warnings.append(f"That's {total_dup} duplicate stitches. Lovely, but give yourself a few evenings.")

    g = req.gauge
    finished = {
        "chest": round(2 * counts.cast_on / g.sts * 10, 1),
        "length": round(counts.length_rows / g.rows * 10, 1),
        "armhole_depth": round((counts.length_rows - counts.armhole_marker_row) / g.rows * 10, 1),
        "sleeve_top": round(counts.sleeve_top / g.sts * 10, 1),
        "cuff": round(counts.sleeve_cast_on / g.sts * 10, 1),
        "sleeve_length": round(counts.sleeve_rows / g.rows * 10, 1),
        "neck_width": round(counts.neck.width / g.sts * 10, 1),
        "front_neck_depth": round(counts.neck.front_depth_rows / g.rows * 10, 1),
    }
    return DropResult(
        garment="drop",
        counts=counts,
        finished_cm=finished,
        motif_chart=primary.motif_chart,
        places=primary.places,
        duplicate_stitches=total_dup,
        instructions=write_pattern(req, counts, primary.places, primary.motif_chart, tuple(layers)),
        warnings=tuple(warnings),
        main_motif=primary.main_motif,
        layers=tuple(layers),
    )
