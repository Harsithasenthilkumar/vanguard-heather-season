"""AI motif pictures: the request to Stability, and the traced grid the engine accepts."""

import io
import json

import pytest

import motif_picture
from engine import blindbox, picture
from engine.design import design

HEART = ["..........", "..##..##..", ".########.", ".########.", "..######..", "...####...", "....##....", ".........."]


class FakeStability:
    def __init__(self, reply):
        self.reply, self.sent = reply, None

    def invoke_model(self, modelId, body):
        self.sent = json.loads(body)
        return {"body": io.BytesIO(json.dumps(self.reply).encode())}


@pytest.fixture(autouse=True)
def model_env(monkeypatch):
    monkeypatch.setenv("MOTIF_MODEL_ID", "stability.stable-image-core-v1:1")


def test_request_asks_for_a_flat_two_colour_icon():
    client = FakeStability({"images": ["png"], "finish_reasons": [None], "seeds": [3]})
    assert motif_picture.generate(client, {"subject": "a sleeping fox", "seed": 3}) == {"image": "png"}
    assert "a sleeping fox" in client.sent["prompt"] and "white background" in client.sent["prompt"]
    assert client.sent["aspect_ratio"] == "1:1" and client.sent["output_format"] == "png" and client.sent["seed"] == 3


def test_a_refused_picture_explains_itself():
    client = FakeStability({"images": [""], "finish_reasons": ["Filter reason: prompt"], "seeds": [1]})
    with pytest.raises(ValueError, match="couldn't draw"):
        motif_picture.generate(client, {"subject": "a fox"})


@pytest.mark.parametrize("bad", [{}, {"subject": "x"}, {"subject": "<script>"}, {"subject": "fox", "seed": -1}])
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
    base = {"for": "me", "fit": "men", "skill": "expert", "answers": {f"q{n}": 0 for n in range(3, 10)},
            "size": "L", "seed": 5}
    p = blindbox.build(base)["personality"]
    assert "motif" in p["why"][p["motif_line"]]
