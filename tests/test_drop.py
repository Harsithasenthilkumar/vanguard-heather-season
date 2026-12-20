"""Drop-shoulder garment: sizes, necklines and placements give consistent, wearable pieces."""

import pytest

from engine import drop, sizes
from engine.design import design

BASE = {
    "garment": "drop",
    "group": "women",
    "size": "M",
    "ease_cm": 15,
    "gauge": {"sts": 22, "rows": 30},
    "colours": ["#222c48", "#f0dcc3"],
    "motif": "hearts",
    "scale": "S",
    "level": "beginner",
    "neckline": "crew",
    "placement": "chest",
}


def req(**changes):
    return drop.DropRequest.from_dict({**BASE, **changes})


def cases():
    for group, chart in sizes.CHARTS.items():
        for size in chart:
            for neckline, spec in drop.NECKLINES.items():
                if group in spec.groups:
                    yield group, size.key, neckline


@pytest.mark.parametrize("group,size,neckline", list(cases()))
def test_every_size_and_neckline_makes_consistent_pieces(group, size, neckline):
    r = drop.run_drop(req(group=group, size=size, neckline=neckline, ease_cm=8 if group == "kids" else 15))
    c, n = r.counts, r.counts.neck
    assert 2 * c.shoulder + n.width == c.cast_on
    assert c.hem_rows < c.armhole_marker_row < c.length_rows - n.front_depth_rows + n.front_depth_rows // 2
    assert c.sleeve_cast_on <= c.sleeve_top
    if c.sleeve_increases:
        assert c.cuff_rows + c.sleeve_increases * c.sleeve_increase_every <= c.sleeve_rows
    if neckline == "boat":
        assert n.band_pickup == 0 and not n.shoulder_opening
    else:
        assert n.back_bind_off + 2 * n.back_side_decreases == n.width
        head = sizes.head(group, sizes.find(group, size))
        fits_over_head = n.band_pickup / 22 * 10 * drop.RIB_STRETCH >= head
        assert fits_over_head or n.shoulder_opening
    if neckline in ("crew", "scoop", "mock", "turtle"):
        assert n.centre_bind_off + 2 * n.side_decreases == n.width
        assert 2 * n.side_decreases <= n.front_depth_rows


def test_finished_chest_is_body_plus_ease():
    r = drop.run_drop(req())
    assert abs(r.finished_cm["chest"] - (sizes.find("women", "M").chest + 15)) < 1.5


def test_adult_necks_never_need_buttons_and_babies_do():
    assert not drop.run_drop(req(size="XS")).counts.neck.shoulder_opening
    assert drop.run_drop(req(group="kids", size="0-4m", ease_cm=8)).counts.neck.shoulder_opening
    assert any(
        "buttons" in step
        for s in drop.run_drop(req(group="kids", size="0-4m", ease_cm=8)).instructions
        for step in s.steps
    )


@pytest.mark.parametrize("placement", list(drop.PLACEMENTS))
def test_motifs_land_inside_their_piece(placement):
    r = drop.run_drop(req(placement=placement, motif="snowflake"))
    c, h, w = r.counts, len(r.motif_chart), len(r.motif_chart[0])
    for p in r.places:
        width = c.sleeve_top if p.piece == "sleeve" else c.cast_on
        top = c.sleeve_rows if p.piece == "sleeve" else c.length_rows
        assert 0 <= p.stitch and p.stitch + w <= width
        assert c.hem_rows <= p.row and p.row + h <= top


def test_custom_measurements_change_the_pattern():
    standard = drop.run_drop(req())
    longer = drop.run_drop(req(measurements={"length_cm": 70, "arm_length_cm": 60}))
    assert longer.counts.length_rows > standard.counts.length_rows
    assert longer.counts.sleeve_rows > standard.counts.sleeve_rows


def test_custom_chest_without_a_size_uses_the_nearest_chart_size():
    r = drop.run_drop(drop.DropRequest.from_dict({**{k: v for k, v in BASE.items() if k != "size"}, "chest_cm": 99}))
    assert abs(r.counts.cast_on - (99 + 15) / 2 * 2.2) <= 2
    assert r.counts.length_rows == drop.run_drop(req(size="M")).counts.length_rows  # 99 cm is nearest to M


@pytest.mark.parametrize(
    "bad",
    [
        {"group": "teens"},
        {"size": "XXS"},
        {"neckline": "henley"},
        {"group": "men", "size": "M", "neckline": "boat"},
        {"placement": "pocket"},
        {"measurements": {"height_cm": 170}},
        {"measurements": {"wrist_cm": 2}},
        {"colours": ["#111111", "#111111"]},
        {"motif": {"custom": ["#.", ".#"]}},
    ],
)
def test_bad_requests_explain_themselves(bad):
    with pytest.raises(ValueError):
        req(**bad)


def test_too_big_motif_says_what_to_do():
    with pytest.raises(ValueError, match="too big"):
        drop.run_drop(req(motif={"text": "I LOVE MY DOG SO MUCH"}, placement="chest"))


def test_design_dispatches_on_garment():
    assert design(BASE)["garment"] == "drop"
    with pytest.raises(ValueError, match="garment"):
        design(BASE | {"garment": "cape"})
