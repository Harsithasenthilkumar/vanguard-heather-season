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
    assert body["image"] == PNG and body["control_strength"] == 0.8
    assert "ruffle trim" in body["prompt"] and "#B03A6B" in body["prompt"]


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


def test_the_flat_sweater_gets_its_own_photo_prompt():
    body = json.loads(json.dumps(photo.photo_request({**GOOD, "style": "drop-kids"})))
    assert "drop-shoulder" in body["prompt"] and "children's" in body["prompt"]
