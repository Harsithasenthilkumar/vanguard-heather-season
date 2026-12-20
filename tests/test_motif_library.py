"""Every motif in the library must give a knittable sweater for every style, at every level that offers it."""

import json
from pathlib import Path

import pytest

from engine.api import run
from engine.models import LEVELS, DesignRequest
from engine.motifs import BORDER_NAME, library
from engine.styles import STYLES

BASE = json.loads((Path(__file__).parent.parent / "docs" / "mock_request.json").read_text())
KIDS_CHEST = {"kids": 58.5}
MOTIFS = [name for name in library() if name != BORDER_NAME]


def cases():
    for motif in MOTIFS:
        for level, rules in LEVELS.items():
            if rules.motifs is not None and motif not in rules.motifs:
                continue
            for style_key, style in STYLES.items():
                yield motif, level, style_key, style


@pytest.mark.parametrize("motif,level,style_key,style", list(cases()))
def test_motif_knits_for_every_style(motif, level, style_key, style):
    request = dict(BASE, motif=motif, level=level, style=style_key, scale="S", bands=1,
                   chest_cm=KIDS_CHEST.get(style.group, 96), ease_cm=style.default_ease_cm)
    result = run(DesignRequest.from_dict(request))
    assert result.bands[0].chart, f"{motif} made an empty chart"


def test_motif_size_is_sensible():
    for name in MOTIFS:
        grid = library()[name]
        assert 5 <= len(grid) <= 16 and 5 <= len(grid[0]) <= 16, f"{name} should be 5 to 16 wide and tall"


def test_beginner_motifs_all_exist():
    missing = set(LEVELS["beginner"].motifs) - set(MOTIFS)
    assert not missing, f"beginner level lists motifs with no file yet: {sorted(missing)}"
