import pytest

from engine import fit, floats, yoke
from engine.api import run
from engine.models import DesignRequest

BASE = {
    "chest_cm": 96, "ease_cm": 8, "gauge": {"sts": 22, "rows": 30},
    "colours": ["#1F3A5F", "#F2EFE6"], "motif": "snowflake",
    "bands": 3, "scale": "M", "level": "intermediate", "style": "men-crew",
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


def test_catch_long_float_without_changing_the_design():
    grid = [[1] * 9 + [0, 0, 0]]
    catches = floats.float_catches(grid, 5)
    assert len(catches) == 1 and floats.longest_float(grid, catches) <= 5
    assert grid == [[1] * 9 + [0, 0, 0]]


def test_float_across_tile_edge():
    grid = [[1, 1, 1, 0, 1, 1, 1, 1]]  # run of 7 ones wraps round
    assert floats.longest_float(grid) == 7
    assert floats.longest_float(grid, floats.float_catches(grid, 5)) <= 5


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
        assert floats.longest_float(band.chart, band.catch_stitches) <= request.float_limit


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
    assert floats.longest_float(band.chart, band.catch_stitches) <= 5


@pytest.mark.parametrize(
    "text,match", [("A" * 30, "at most"), ("€uro", "can't be knitted"), ("   ", "empty")]
)
def test_bad_phrase_explains_itself(text, match):
    with pytest.raises(ValueError, match=match):
        run(req(motif={"text": text}, bands=1, scale="S"))


def test_phrase_needs_intermediate():
    with pytest.raises(ValueError, match="intermediate"):
        req(level="beginner", motif={"text": "WOOF"}, scale="S", bands=1)


def _all_steps(result):
    return [step for section in result.instructions for step in section.steps]


def test_pattern_has_all_sections_in_order():
    names = [s.section for s in run(req()).instructions]
    assert names == ["Materials", "Gauge", "Neck", "Yoke", "Divide for body and sleeves", "Body",
                     "Sleeves (make 2)", "Finishing"]


def test_pattern_uses_the_real_counts():
    result = run(req())
    c = result.counts
    text = " ".join(_all_steps(result))
    for n in (c.neck, c.yoke_end, c.body, c.upper_sleeve, c.wrist, c.sleeve_on_hold):
        assert str(n) in text
    for band in result.bands:
        assert f"{band.tile_width} stitches {band.repeats} times" in text


def test_increase_steps_add_up():
    result = run(req())
    for inc in result.increases:
        assert f"You now have {inc.after} stitches." in " ".join(_all_steps(result))


def test_beginner_gets_two_colour_help():
    beginner = run(req(level="beginner", motif="hearts", scale="S", bands=1))
    assert any("New to two colours" in s for s in _all_steps(beginner))
    assert not any("New to two colours" in s for s in _all_steps(run(req())))


from engine.styles import STYLES  # noqa: E402


@pytest.mark.parametrize("style", list(STYLES))
def test_every_style_writes_a_full_pattern(style):
    spec = STYLES[style]
    chest = 63.5 if spec.group == "kids" else 96
    level = "beginner" if spec.group == "kids" else "intermediate"
    result = run(req(style=style, chest_cm=chest, motif="hearts", scale="S", bands=1, level=level))
    assert len(result.instructions) == 8
    for band in result.bands:
        assert floats.longest_float(band.chart, band.catch_stitches) <= result_limit(style, level)


def result_limit(style, level):
    from engine.models import LEVELS
    limit = LEVELS[level].float_limit
    return min(limit, 3) if STYLES[style].group == "kids" else limit


def test_ruffle_ends_in_frills():
    result = run(req(style="women-ruffle"))
    text = " ".join(_all_steps(result))
    assert f"doubling to {result.counts.body * 2} stitches." in text
    assert f"doubling to {result.counts.wrist * 2} stitches." in text


def test_balloon_sleeve_gathers_at_the_cuff():
    result = run(req(style="women-balloon"))
    sleeve = " ".join(next(s for s in result.instructions if s.section.startswith("Sleeves")).steps)
    assert "with no decreases" in sleeve and f"You now have {result.counts.wrist} stitches." in sleeve
    assert "cropped" in " ".join(_all_steps(result))


def test_turtleneck_and_rolled_edges():
    turtle = " ".join(_all_steps(run(req(style="men-turtle"))))
    assert "folds down in half" in turtle
    rugged = run(req(style="men-rugged"))
    body = " ".join(next(s for s in rugged.instructions if s.section == "Body").steps)
    assert "rolls up by itself" in body and "rib" not in body


@pytest.mark.parametrize("chest", [53, 58.5, 63.5, 67, 71])  # Craft Yarn Council child sizes 2 to 10
def test_kids_sizes_work_and_keep_floats_short(chest):
    request = req(style="kids-classic", chest_cm=chest, ease_cm=8, motif="hearts", scale="S", bands=1)
    assert request.float_limit == 3
    for band in run(request).bands:
        assert floats.longest_float(band.chart, band.catch_stitches) <= 3


def test_style_is_required():
    with pytest.raises(ValueError, match="style"):
        DesignRequest.from_dict({k: v for k, v in BASE.items() if k != "style"})


def test_chart_is_exactly_the_motif():
    from engine import fit, motifs
    request = req(motif="snowflake", scale="M", bands=1, level="intermediate")
    band = run(request).bands[0]
    tile = fit.stretch_for_gauge(fit.enlarge(motifs.load("snowflake"), 2), 22, 30)
    left = (band.tile_width - len(tile[0])) // 2
    for row, motif_row in zip(band.chart, tile, strict=True):
        assert row[left : left + len(motif_row)] == motif_row
