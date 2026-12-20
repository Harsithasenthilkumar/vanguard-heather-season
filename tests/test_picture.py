"""AI motif pictures: the request to Stability, and the traced grid the engine accepts."""

import pytest

import motif_picture
from engine import blindbox, picture
from engine.design import design

HEART = ["..........", "..##..##..", ".########.", ".########.", "..######..", "...####...", "....##....", ".........."]


HEART_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" fill="#ffffff"/>'
    '<path d="M50 85 L15 45 A18 18 0 0 1 50 25 A18 18 0 0 1 85 45 Z" fill="#1b2a41"/></svg>'
)


class FakeNova:
    def __init__(self, text):
        self.text, self.sent = text, None

    def converse(self, **kwargs):
        self.sent = kwargs
        return {"output": {"message": {"content": [{"text": self.text}]}}}


@pytest.fixture(autouse=True)
def model_env(monkeypatch):
    monkeypatch.setenv("MOTIF_MODEL_ID", "us.amazon.nova-2-lite-v1:0")


def test_nova_draws_a_flat_icon_as_svg():
    client = FakeNova("Here you go:\n" + HEART_SVG + "\nEnjoy!")
    assert motif_picture.generate(client, {"subject": "a heart"}) == {"svg": HEART_SVG}
    prompt = client.sent["messages"][0]["content"][0]["text"]
    assert "a heart" in prompt and "No text" in prompt and "no logos" in prompt


@pytest.mark.parametrize(
    "reply",
    [
        "no drawing here",
        HEART_SVG.replace("</svg>", "<script>alert(1)</script></svg>"),
        HEART_SVG.replace("<path", '<path onload="x()"'),
        HEART_SVG.replace("<path", '<image href="http://evil.example/a.png"/><path'),
        "<svg>" + "x" * 40_000 + "</svg>",
    ],
)
def test_unusable_or_unsafe_drawings_are_refused(reply):
    with pytest.raises(ValueError):
        motif_picture.generate(FakeNova(reply), {"subject": "a heart"})


@pytest.mark.parametrize("bad", [{}, {"subject": "x"}, {"subject": "<script>"}, {"subject": 5}])
def test_bad_picture_requests_raise(bad):
    with pytest.raises(ValueError):
        motif_picture.picture_request(bad)


def test_traced_picture_is_trimmed_not_mirrored():
    grid = picture.tidy(HEART)
    assert len(grid) == 6 and len(grid[0]) == 8  # blank border rows and columns trimmed


@pytest.mark.parametrize("rows", [["#" * 10] * 10, ["....#....."] + ["." * 10] * 6, ["##", "###"]])
def test_unknittable_tracings_are_refused(rows):
    with pytest.raises(ValueError):
        picture.tidy(rows)


@pytest.mark.parametrize("garment", ["yoke", "drop"])
def test_a_traced_picture_knits_on_both_garments_at_any_level(garment):
    base = {
        "chest_cm": 94,
        "ease_cm": 10,
        "gauge": {"sts": 22, "rows": 30},
        "colours": ["#222c48", "#f0dcc3"],
        "motif": {"picture": HEART},
        "scale": "S",
        "level": "beginner",
    }
    extra = (
        {"garment": "yoke", "bands": 1, "style": "women-rollneck"}
        if garment == "yoke"
        else {"garment": "drop", "group": "women", "size": "M", "neckline": "crew", "placement": "centre"}
    )
    assert design(base | extra)["garment"] == garment


def test_surprise_me_gives_the_ai_a_subject_unless_it_is_words():
    base = {
        "for": "me",
        "fit": "women",
        "skill": "beginner",
        "answers": {f"q{n}": 1 for n in range(3, 10)},
        "size": "M",
        "seed": 2,
    }
    assert blindbox.build(base)["picture_subject"]
    named = blindbox.build(base | {"obsessions": {"pet": {"kind": "dog", "name": "Bruno"}}})
    assert named["picture_subject"] is None and named["request"]["motif"] == {"text": "BRUNO'S MOM"}
    note = blindbox.build(base | {"note": "a cosy fox!! 🦊"})
    assert note["picture_subject"] == "a cosy fox"


def test_motif_line_points_at_the_motif_reason():
    base = {
        "for": "me",
        "fit": "men",
        "skill": "expert",
        "answers": {f"q{n}": 0 for n in range(3, 10)},
        "size": "L",
        "seed": 5,
    }
    p = blindbox.build(base)["personality"]
    assert "motif" in p["why"][p["motif_line"]]
