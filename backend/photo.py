"""AI product photo of a design, made with Stability AI's Control Structure model on Amazon Bedrock.

The browser sends its knitted-look preview; the model keeps that layout (shape, yoke, bands) and makes
it look like a photo. The photo is inspiration only: the chart is the exact pattern.
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
from typing import Any

from engine.models import HEX_COLOUR
from engine.styles import STYLES

MAX_IMAGE_BYTES = 4 * 1024 * 1024
CONTROL_STRENGTH = 0.8  # how closely the photo follows the preview (0 to 1)
NEGATIVE_PROMPT = "person, model, mannequin, hanger, text, logo, watermark, cables, extra patterns, blurry"
_DATA_URL_PREFIX = re.compile(r"^data:image/(png|jpeg|webp);base64,")


DROP_STYLES = {"drop-women": "women's", "drop-men": "men's", "drop-kids": "children's"}


def build_prompt(style: str, colours: tuple[str, str]) -> str:
    if style in DROP_STYLES:
        return (
            f"Product photo of a hand-knitted wool {DROP_STYLES[style]} drop-shoulder pullover sweater in "
            f"{colours[1]}, with the motif embroidered in {colours[0]}, exactly the shape, neckline and motif "
            "placement of the sketch, laid flat on a light grey studio background, soft natural light, "
            "visible knit stitches"
        )
    spec = STYLES[style]
    who = {"women": "women's", "men": "men's", "kids": "children's"}[spec.group]
    return (
        f"Product photo of a hand-knitted wool {who} round-yoke pullover sweater, {spec.label.lower()} style, "
        f"Fair Isle colourwork yoke in {colours[0]} on a {colours[1]} background, exactly the motifs and layout of "
        "the sketch, laid flat on a light grey studio background, soft natural light, visible knit stitches"
    )


def photo_request(data: dict[str, Any]) -> dict[str, Any]:
    """Validate the browser's request and build the Bedrock request body."""
    style = data.get("style")
    if style not in STYLES and style not in DROP_STYLES:
        raise ValueError(f"style must be one of: {', '.join([*STYLES, *DROP_STYLES])}")
    colours = data.get("colours")
    if not isinstance(colours, list) or len(colours) != 2:
        raise ValueError("colours must be exactly 2 hex colours like \"#1F3A5F\"")
    if not all(isinstance(c, str) and HEX_COLOUR.match(c) for c in colours):
        raise ValueError("colours must be exactly 2 hex colours like \"#1F3A5F\"")
    image = data.get("image")
    if not isinstance(image, str) or not image:
        raise ValueError("image must be the preview as a base64 PNG or JPEG")
    image = _DATA_URL_PREFIX.sub("", image)
    try:
        size = len(base64.b64decode(image, validate=True))
    except binascii.Error as e:
        raise ValueError("image is not valid base64") from e
    if size > MAX_IMAGE_BYTES:
        raise ValueError("image is too large: send the preview at about 700 x 780 pixels")
    return {
        "prompt": build_prompt(style, (colours[0], colours[1])),
        "negative_prompt": NEGATIVE_PROMPT,
        "image": image,
        "control_strength": CONTROL_STRENGTH,
        "output_format": "jpeg",
    }


def generate(client: Any, data: dict[str, Any]) -> dict[str, Any]:
    """Call the model. Returns {"image": base64 jpeg}. Raises ValueError when the model refuses."""
    response = client.invoke_model(modelId=os.environ["PHOTO_MODEL_ID"], body=json.dumps(photo_request(data)))
    body = json.loads(response["body"].read())
    reason = (body.get("finish_reasons") or [None])[0]
    if reason is not None:
        raise ValueError(f"the photo couldn't be made ({reason}). Try other colours or another motif.")
    return {"image": body["images"][0]}
