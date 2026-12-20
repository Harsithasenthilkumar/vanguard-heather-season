import pytest

from engine import fit, floats, yoke
from engine.api import run
from engine.models import DesignRequest

BASE = {
    "chest_cm": 96, "ease_cm": 8, "gauge": {"sts": 22, "rows": 30},
    "colours": ["#1F3A5F", "#F2EFE6"], "motif": "snowflake",
    "bands": 3, "scale": "M", "level": "intermediate",
}


def req(**changes):
    return DesignRequest.from_dict({**BASE, **changes})


@pytest.mark.parametrize("bad", [
    {"chest_cm": -5}, {"colours": ["#000000"]}, {"bands": 2}, {"scale": "XL"},
    {"motif": {"custom": ["#.", "#"]}, "level": "expert"},
    {"motif": {"custom": ["." * 30] * 2}, "level": "expert"},
    {"level": "pro"}, {"level": "beginner"}, {"motif": {"custom": ["#.#"]}},
])
def test_bad_input_raises(bad):
    with pytest.raises(ValueError):
        run(req(**bad))


def test_fit_repeat_close_count():
    assert fit.fit_repeat(229, 12)[1] in (228, 230)


def test_fit_repeat_rejects_big_change():
    with pytest.raises(ValueError):
        fit.fit_repeat(30, 40)


def test_gauge_stretch():
    assert len(fit.stretch_for_gauge([[1] * 11] * 11, 22, 30)) == 15


def test_break_long_float():
    grid = [[1] * 9 + [0, 0, 0]]
    fixed, added = floats.break_floats(grid, 5)
    assert floats.longest_float(fixed) <= 5 and len(added) == 1


def test_float_across_tile_edge():
    grid = [[1, 1, 1, 0, 1, 1, 1, 1]]  # run of 7 ones wraps round
    fixed, _ = floats.break_floats(grid, 5)
    assert floats.longest_float(fixed) <= 5


def test_increases_even_and_distinct():
    inc = yoke.increase_round(96, 144)
    assert len(set(inc.positions)) == 48 and max(inc.positions) < 96


@pytest.mark.parametrize("level,motif,scale,bands", [
    ("beginner", "hearts", "S", 1),
    ("intermediate", "snowflake", "S", 3),
    ("intermediate", "snowflake", "M", 3),
    ("intermediate", "reindeer", "M", 1),
    ("expert", "snowflake", "L", 3), ("expert", "reindeer", "S", 3),
])
def test_every_band_is_knittable(level, motif, scale, bands):
    request = req(level=level, motif=motif, scale=scale, bands=bands)
    for band in run(request).bands:
        assert band.stitches % band.tile_width == 0
        assert floats.longest_float(band.chart) <= request.float_limit


def test_stitches_add_up_at_divide():
    c = run(req()).counts
    assert c.yoke_end - 2 * c.sleeve_on_hold + 2 * c.underarm == c.body


def test_too_big_motif_explains_itself():
    with pytest.raises(ValueError, match="smaller scale"):
        run(req(motif="reindeer", scale="L", level="expert"))


def test_level_explains_what_to_change():
    with pytest.raises(ValueError, match="higher level"):
        req(level="beginner", motif="hearts", scale="S", bands=3)


@pytest.mark.parametrize("text", ["LET IT SNOW", "Woof!", "Play it again", "I ♥ MY DOG"])
def test_phrase_band_is_knittable(text):
    result = run(req(motif={"text": text}, scale="S", bands=1))
    band = result.bands[0]
    assert band.stitches % band.tile_width == 0 and band.repeats >= 1
    assert floats.longest_float(band.chart) <= 5


@pytest.mark.parametrize(
    "text,match", [("A" * 30, "at most"), ("€uro", "can't be knitted"), ("   ", "empty")]
)
def test_bad_phrase_explains_itself(text, match):
    with pytest.raises(ValueError, match=match):
        run(req(motif={"text": text}, bands=1, scale="S"))


def test_phrase_needs_intermediate():
    with pytest.raises(ValueError, match="intermediate"):
        req(level="beginner", motif={"text": "WOOF"}, scale="S", bands=1)
