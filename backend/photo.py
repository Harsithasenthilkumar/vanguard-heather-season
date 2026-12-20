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
CONTROL_STRENGTH = 0.95  # how closely the photo follows the preview's shapes (0 to 1)
NEGATIVE_PROMPT = (
    "person, model, mannequin, hanger, logo, watermark, cables, stripes, extra patterns, extra motifs, "
    "different colours, blurry"
)
_DATA_URL_PREFIX = re.compile(r"^data:image/(png|jpeg|webp);base64,")


DROP_STYLES = {"drop-women": "women's", "drop-men": "men's", "drop-kids": "children's"}
MOTIF_TEXT = re.compile(r"^[A-Za-z0-9 '\"♥!?.,\-]{1,60}$")
PLACES = {
    "chest": "a small motif on the left chest", "centre": "one big motif in the middle of the front",
    "back": "one big motif on the back", "sleeve": "a motif near the top of each sleeve",
    "hem": "a row of motifs just above the hem", "scattered": "motifs scattered over the front",
}

# Image models understand colour names far better than hex codes.
_COLOUR_NAMES = {
    "black": (20, 20, 20), "charcoal grey": (60, 60, 64), "grey": (128, 128, 132), "light grey": (200, 200, 204),
    "white": (250, 250, 250), "cream": (241, 228, 205), "oatmeal beige": (222, 205, 178), "camel": (193, 154, 107),
    "chocolate brown": (78, 52, 38), "rust": (170, 80, 45), "burgundy": (110, 30, 45), "berry red": (150, 40, 75),
    "red": (190, 30, 40), "coral": (240, 120, 100), "pink": (230, 150, 175), "pale pink": (245, 215, 225),
    "raspberry": (180, 25, 80), "lavender": (200, 185, 230), "plum": (80, 55, 105), "purple": (110, 60, 150),
    "navy blue": (30, 40, 75), "royal blue": (40, 70, 190), "sky blue": (140, 180, 225), "pale blue": (215, 230, 245),
    "teal": (20, 100, 105), "forest green": (40, 80, 60), "sage green": (155, 175, 145), "olive": (110, 110, 50),
    "mustard yellow": (210, 165, 40), "butter yellow": (250, 235, 180), "orange": (230, 120, 30),
}


def colour_name(hex_colour: str) -> str:
    r, g, b = (int(hex_colour[i : i + 2], 16) for i in (1, 3, 5))
    return min(_COLOUR_NAMES, key=lambda n: sum((a - c) ** 2 for a, c in zip((r, g, b), _COLOUR_NAMES[n], strict=True)))


def build_prompt(style: str, colours: tuple[str, str], motif: str | None = None, placement: str | None = None) -> str:
    pattern, main = colour_name(colours[0]), colour_name(colours[1])
    what = f"{motif} motifs" if motif else "motifs"
    if style in DROP_STYLES:
        where = PLACES.get(placement or "", "the motif")
        return (
            f"Product photo of a hand-knitted wool {DROP_STYLES[style]} drop-shoulder pullover sweater, "
            f"solid {main} knit, with {where} embroidered in {pattern}: {what}, exactly the shape, neckline, "
            "motif and placement of the sketch, laid flat on a light grey studio background, soft natural light, "
            "visible knit stitches"
        )
    spec = STYLES[style]
    who = {"women": "women's", "men": "men's", "kids": "children's"}[spec.group]
    return (
        f"Product photo of a hand-knitted wool {who} round-yoke pullover sweater, {spec.label.lower()} style, "
        f"{main} body, Fair Isle colourwork yoke of {pattern} {what} on {main}, exactly the motifs and layout of "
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
    motif = data.get("motif")
    if motif is not None and not (isinstance(motif, str) and MOTIF_TEXT.match(motif)):
        raise ValueError("motif must be a short description, like \"snowflake\" or the words \"ON REPEAT\"")
    placement = data.get("placement")
    if placement is not None and placement not in PLACES:
        raise ValueError(f"placement must be one of: {', '.join(PLACES)}")
    return {
        "prompt": build_prompt(style, (colours[0], colours[1]), motif, placement),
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
