import json

import pytest

import ai_design
from engine import aimotif
from engine.api import run
from engine.models import DesignRequest

HEART = ["..##...##..", ".####.####.", "###########", "###########", ".#########.",
         "..#######..", "...#####...", "....###....", ".....#....."]
GOOD = {"answers": {"evening": "cosy at home", "love": "dogs", "feel": "calm"},
        "level": "beginner", "style": "kids-classic"}


class FakeNova:
    def __init__(self, text):
        self.text, self.calls = text, []

    def converse(self, **kwargs):
        self.calls.append(kwargs)
        return {"output": {"message": {"content": [{"text": self.text}]}}}


@pytest.fixture(autouse=True)
def model_env(monkeypatch):
    monkeypatch.setenv("DESIGN_MODEL_ID", "us.amazon.nova-2-lite-v1:0")


def test_ai_motif_is_tidied_and_explained():
    reply = "Here you go: " + json.dumps({"name": "Puppy Hearts", "why": "Because you love dogs.", "rows": HEART})
    client = FakeNova(reply)
    out = ai_design.design(client, GOOD)
    assert out["name"] == "Puppy Hearts" and all(len(r) == aimotif.SIZE for r in out["rows"])
    assert all(r == r[::-1] for r in out["rows"])
    assert "dogs" in client.calls[0]["messages"][0]["content"][0]["text"]


def test_ai_motif_makes_a_knittable_design_at_any_level():
    rows = aimotif.as_rows(aimotif.tidy(HEART))
    request = DesignRequest.from_dict({
        "chest_cm": 63.5, "ease_cm": 8, "gauge": {"sts": 22, "rows": 30}, "colours": ["#C0392B", "#FFF6E5"],
        "motif": {"ai": rows}, "bands": 1, "scale": "S", "level": "beginner", "style": "kids-classic"})
    result = run(request)
    assert list(result.main_motif) == rows


def test_lopsided_drawing_is_mirrored():
    grid = aimotif.tidy(["###........"] * 6)
    assert all(row == row[::-1] for row in grid)


@pytest.mark.parametrize("reply", ["no json here", json.dumps({"rows": "nope", "name": "x", "why": "y"}),
                                   json.dumps({"name": "x", "why": "y", "rows": ["...", "..."]})])
def test_broken_ai_replies_explain_themselves(reply):
    with pytest.raises(ValueError, match="Generate again"):
        ai_design.design(FakeNova(reply), GOOD)


@pytest.mark.parametrize(
    "bad", [{"answers": {}}, {"answers": {"q": "x" * 50}}, {"level": "pro"}, {"style": "cardigan"}]
)
def test_bad_ai_requests_raise(bad):
    with pytest.raises(ValueError):
        ai_design.design(FakeNova("{}"), {**GOOD, **bad})


def test_the_flat_sweater_can_ask_for_an_ai_motif():
    prompt = ai_design.build_prompt({"draw": "a running shoe"}, "beginner", ai_design.DROP_STYLE)
    assert "drop-shoulder" in prompt and "No logos" in prompt
