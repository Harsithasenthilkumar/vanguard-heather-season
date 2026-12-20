import base64
import io
import json

import pytest

import photo

PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 100).decode()
GOOD = {"style": "women-ruffle", "colours": ["#B03A6B", "#F7EDEB"], "image": PNG}


class FakeBedrock:
    def __init__(self, reply):
        self.reply, self.calls = reply, []

    def invoke_model(self, modelId, body):
        self.calls.append((modelId, json.loads(body)))
        return {"body": io.BytesIO(json.dumps(self.reply).encode())}


@pytest.fixture(autouse=True)
def model_env(monkeypatch):
    monkeypatch.setenv("PHOTO_MODEL_ID", "us.stability.stable-image-control-structure-v1:0")


def test_request_follows_the_preview_and_names_the_style():
    body = photo.photo_request({**GOOD, "image": "data:image/png;base64," + PNG})
    assert body["image"] == PNG and body["control_strength"] == photo.CONTROL_STRENGTH
    assert "ruffle trim" in body["prompt"] and "raspberry" in body["prompt"] and "#" not in body["prompt"]


def test_colour_weights_and_neck_reach_the_prompt():
    body = photo.photo_request({**GOOD, "style": "women-balloon", "colours": ["#286040", "#e696af"], "neck": "turtle"})
    prompt = body["prompt"]
    assert prompt.startswith("(pink knitted sweater body:1.4)")
    assert "cropped balloon style, (tall folded turtleneck:1.2)" in prompt
    assert "(plain pink body and sleeves below the yoke:1.2)" in prompt
    assert "(motifs on the body or sleeves:1.3)" in body["negative_prompt"]
    assert body["negative_prompt"].endswith("(forest green sweater body:1.3)")
    assert "turtleneck" not in photo.photo_request({**GOOD, "style": "women-ruffle"})["prompt"]
    drop = photo.photo_request({**GOOD, "style": "drop-men", "neck": "v", "motif": "pine", "placement": "chest"})
    assert "(V-neck:1.2)" in drop["prompt"]


def test_the_photo_can_design_the_motif_for_the_chart():
    body = photo.photo_request({**GOOD, "style": "drop-kids", "motif": "fox", "placement": "centre",
                                "motif_share": 0.25, "design_motif": True})
    assert "one small fox motif in the middle of the front, a bold simple design knitted" in body["prompt"]
    assert "motif and placement" not in body["prompt"] and body["control_strength"] == photo.DESIGN_STRENGTH


def test_drop_shoulder_negative_prompt_is_placement_aware():
    sleeve = photo.photo_request({**GOOD, "style": "drop-women", "motif": "cherry", "placement": "sleeve"})
    assert "plain solid torso and chest with no pattern" in sleeve["prompt"]
    assert "motifs on the chest" in sleeve["negative_prompt"]
    assert "raglan sleeves" in sleeve["negative_prompt"]
    assert "motifs on the body or sleeves" not in sleeve["negative_prompt"]

    chest = photo.photo_request({**GOOD, "style": "drop-men", "motif": "pine", "placement": "chest", "view": "front"})
    assert "plain solid sleeves" in chest["prompt"]
    assert "motifs on the sleeves" in chest["negative_prompt"]
    assert "motifs on the back" not in chest["negative_prompt"]

    back_front_view = photo.photo_request({**GOOD, "style": "drop-women", "motif": "star", "placement": "back",
                                           "view": "front"})
    assert "motifs on the chest" in back_front_view["negative_prompt"]


def test_optional_seed_is_validated_and_forwarded():
    assert "seed" not in photo.photo_request(GOOD)
    assert photo.photo_request({**GOOD, "seed": 42})["seed"] == 42
    for bad in (-1, "42", True, 5_000_000_000):
        with pytest.raises(ValueError):
            photo.photo_request({**GOOD, "seed": bad})


@pytest.mark.parametrize("bad", [{"design_motif": "yes"}, {"design_motif": True},
                                 {"design_motif": True, "style": "drop-men", "motif": "fox"}])
def test_design_mode_needs_a_flat_sweater_motif_and_place(bad):
    with pytest.raises(ValueError):
        photo.photo_request({**GOOD, **bad})


@pytest.mark.parametrize("bad", [{"style": "cardigan"}, {"colours": ["#000000"]}, {"image": ""}, {"image": "%%%"}])
def test_bad_photo_requests_raise(bad):
    with pytest.raises(ValueError):
        photo.photo_request({**GOOD, **bad})


def test_generate_returns_the_image():
    client = FakeBedrock({"images": ["abc"], "finish_reasons": [None], "seeds": [1]})
    assert photo.generate(client, GOOD) == {"image": "abc"}
    assert client.calls[0][0] == "us.stability.stable-image-control-structure-v1:0"


def test_filtered_photo_explains_itself():
    client = FakeBedrock({"images": [""], "finish_reasons": ["Filter reason: output image"], "seeds": [1]})
    with pytest.raises(ValueError, match="couldn't be made"):
        photo.generate(client, GOOD)


def test_empty_images_raises_clear_error():
    client = FakeBedrock({"images": [], "finish_reasons": [None]})
    with pytest.raises(ValueError, match="came back empty"):
        photo.generate(client, GOOD)


def test_the_flat_sweater_gets_its_own_photo_prompt():
    body = json.loads(json.dumps(photo.photo_request({**GOOD, "style": "drop-kids"})))
    assert "drop-shoulder" in body["prompt"] and "children's" in body["prompt"]


def test_prompt_names_colours_motif_and_placement():
    body = photo.photo_request({**GOOD, "style": "drop-women", "colours": ["#222c48", "#f0dcc3"],
                                "motif": "snowflake", "placement": "back", "view": "back"})
    assert "navy blue" in body["prompt"] and "cream" in body["prompt"] and "#" not in body["prompt"]
    assert "one snowflake motif in the middle of the upper back" in body["prompt"]
    front = photo.photo_request({**GOOD, "style": "drop-women", "motif": "snowflake", "placement": "back"})["prompt"]
    assert "front view" in front and "plain on this side" in front


def test_the_photo_shows_the_side_and_size_of_the_motif():
    back = photo.photo_request({**GOOD, "style": "drop-women", "motif": "rhinestone", "placement": "back",
                                "view": "back", "motif_share": 0.2})["prompt"]
    assert "back view" in back and "one small rhinestone motif in the middle of the upper back" in back
    assert "big" not in back
    hem = photo.photo_request({**GOOD, "style": "drop-men", "motif": "pine", "placement": "hem", "motif_share": 0.6})
    assert "large pine motifs in a row just above the hem" in hem["prompt"]


@pytest.mark.parametrize("bad", [{"motif": "x" * 80}, {"motif": "<script>"}, {"placement": "pocket"},
                                 {"view": "side"}, {"neck": "cowl"}, {"motif_share": 0}, {"motif_share": 2},
                                 {"motif_share": "big"}])
def test_bad_photo_details_are_refused(bad):
    with pytest.raises(ValueError):
        photo.photo_request({**GOOD, **bad})
