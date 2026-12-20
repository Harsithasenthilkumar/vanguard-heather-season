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
DESIGN_STRENGTH = 0.8  # looser when the sketch is a plain sweater and the photo designs the motif
NEGATIVE_PROMPT = (
    "person, model, mannequin, hanger, logo, watermark, cables, stripes, extra patterns, extra motifs, "
    "different colours, blurry"
)
_DATA_URL_PREFIX = re.compile(r"^data:image/(png|jpeg|webp);base64,")


DROP_STYLES = {"drop-women": "women's", "drop-men": "men's", "drop-kids": "children's"}
MOTIF_TEXT = re.compile(r"^[A-Za-z0-9 '\"♥!?.,\-]{1,60}$")
PLACES = {  # where the motif sits; its size comes from the chart
    "chest": "on the left chest", "centre": "in the middle of the front", "back": "in the middle of the upper back",
    "sleeve": "near the top of each sleeve", "hem": "in a row just above the hem",
    "scattered": "scattered over the front",
}
VIEWS = ("front", "back")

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


def _drop_design(pattern: str, motif: str | None, placement: str | None, view: str, share: float | None,
                 design: bool = False) -> str:
    """What the photo should show on this side of a drop-shoulder sweater, sized like the chart."""
    if placement is None:
        return f"with {motif or 'a'} motif embroidered in {pattern}"
    if placement != "sleeve" and (placement == "back") != (view == "back"):
        return "plain on this side, with no motif"
    name = f"{motif} motif" if motif else "motif"
    size = "" if share is None else ("small " if share < 0.3 else "medium-sized " if share < 0.55 else "large ")
    many = placement in ("hem", "scattered")
    what = f"{size}{name}s" if many else f"one {size}{name}" if placement != "sleeve" else f"a {size}{name}"
    plain_note = ", plain solid torso and chest with no pattern" if placement == "sleeve" else ", plain solid sleeves"
    if design:  # the photo designs the motif, and the site traces it into the chart
        return (f"with {what} {PLACES[placement]}, a bold simple design knitted in solid {pattern} "
                f"with crisp edges{plain_note}")
    return f"with {what} {PLACES[placement]}, embroidered in {pattern}{plain_note}"


# Words an image model can picture, for each neckline (round-yoke necks and drop-shoulder necklines).
NECK_WORDS = {
    "rib": "ribbed crew neck", "crew": "ribbed crew neck", "mock": "short mock neck",
    "turtle": "tall folded turtleneck",
    "rolled": "rolled neck edge", "scoop": "low scoop neck", "v": "V-neck", "square": "square neck",
    "boat": "wide boat neck",
}
# Stability gives more weight to what comes first and to (words:weight), so the colours lead, weighted.


def build_prompt(style: str, colours: tuple[str, str], motif: str | None = None, placement: str | None = None,
                 view: str = "front", share: float | None = None, design: bool = False,
                 neck: str | None = None) -> str:
    pattern, main = colour_name(colours[0]), colour_name(colours[1])
    what = f"{motif} motifs" if motif else "motifs"
    ending = "product photo laid flat on a light grey studio background, soft natural light, visible knit stitches"
    if style in DROP_STYLES:
        side = "back view, seen from behind" if view == "back" else "front view"
        neck_part = f", ({NECK_WORDS[neck]}:1.2)" if neck else ""
        return (
            f"({main} knitted sweater body:1.4), {_drop_design(pattern, motif, placement, view, share, design)}"
            f"{neck_part}, hand-knitted wool {DROP_STYLES[style]} drop-shoulder pullover, {side}, exactly the shape, "
            f"neckline{'' if design else ', motif and placement'} of the sketch, {ending}"
        )
    who = {"women": "women's", "men": "men's", "kids": "children's"}[STYLES[style].group]
    return (
        f"({main} knitted sweater body:1.4), "
        f"({pattern} {what} in a Fair Isle ring around the round yoke on {main}:1.3), "
        f"(plain {main} body and sleeves below the yoke:1.2), "
        f"{STYLES[style].label.lower()} style{f', ({NECK_WORDS[neck]}:1.2)' if neck else ''}, "
        f"hand-knitted wool {who} round-yoke pullover, exactly the shape and motifs of "
        f"the sketch, {ending}"
    )


def negative_prompt(style: str, colours: tuple[str, str], placement: str | None = None, view: str = "front") -> str:
    """Also rule out the commonest mistakes: the two colours swapped, motifs in the wrong place."""
    pattern, main = colour_name(colours[0]), colour_name(colours[1])
    if style in DROP_STYLES:
        extra = ["raglan sleeves", "raglan seams", "collar gusset", "V-stitch at neck"]
        if placement == "sleeve":
            extra.append("motifs on the chest, motifs on the front torso, motifs on the body")
        elif placement in ("chest", "centre", "hem", "scattered"):
            extra.append("motifs on the sleeves")
            if view == "back":
                extra.append("motifs on the back")
        elif placement == "back":
            extra.append("motifs on the sleeves")
            if view == "front":
                extra.append("motifs on the chest, motifs on the front")
        base = f"{NEGATIVE_PROMPT}, {', '.join(extra)}"
    else:
        base = f"{NEGATIVE_PROMPT}, (motifs on the body or sleeves:1.3)"
    return base if pattern == main else f"{base}, ({pattern} sweater body:1.3)"


def photo_request(data: dict[str, Any]) -> dict[str, Any]:
    """Validate the browser's request and build the Bedrock request body."""
    style = data.get("style")
    if style not in STYLES and style not in DROP_STYLES:
        raise ValueError(f"style must be one of: {', '.join([*STYLES, *DROP_STYLES])}")
    colours = data.get("colours")
    if not isinstance(colours, list) or len(colours) != 2:
        raise ValueError('colours must be exactly 2 hex colours like "#1F3A5F"')
    if not all(isinstance(c, str) and HEX_COLOUR.match(c) for c in colours):
        raise ValueError('colours must be exactly 2 hex colours like "#1F3A5F"')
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
        raise ValueError('motif must be a short description, like "snowflake" or the words "ON REPEAT"')
    placement = data.get("placement")
    if placement is not None and placement not in PLACES:
        raise ValueError(f"placement must be one of: {', '.join(PLACES)}")
    view = data.get("view", "front")
    if view not in VIEWS:
        raise ValueError("view must be front or back")
    share = data.get("motif_share")
    if share is not None and not (isinstance(share, (int, float)) and 0 < share <= 1):
        raise ValueError("motif_share must be the motif's width as a share of the body width, above 0 and at most 1")
    neck = data.get("neck")
    if neck is not None and neck not in NECK_WORDS:
        raise ValueError(f"neck must be one of: {', '.join(NECK_WORDS)}")
    design = data.get("design_motif", False)
    if not isinstance(design, bool) or (design and not (motif and placement and style in DROP_STYLES)):
        raise ValueError("design_motif needs a drop-shoulder style, a motif and a placement")
    seed = data.get("seed")
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 4_294_967_294):
        raise ValueError("seed must be an integer between 0 and 4294967294")
    payload: dict[str, Any] = {
        "prompt": build_prompt(style, (colours[0], colours[1]), motif, placement, view, share, design, neck),
        "negative_prompt": negative_prompt(style, (colours[0], colours[1]), placement, view),
        "image": image,
        "control_strength": DESIGN_STRENGTH if design else CONTROL_STRENGTH,
        "output_format": "jpeg",
    }
    if seed is not None:
        payload["seed"] = seed
    return payload


def generate(client: Any, data: dict[str, Any]) -> dict[str, Any]:
    """Call the model. Returns {"image": base64 jpeg}. Raises ValueError when the model refuses."""
    response = client.invoke_model(modelId=os.environ["PHOTO_MODEL_ID"], body=json.dumps(photo_request(data)))
    body = json.loads(response["body"].read())
    reason = (body.get("finish_reasons") or [None])[0]
    if reason is not None:
        raise ValueError(f"the photo couldn't be made ({reason}). Try other colours or another motif.")
    images = body.get("images") or []
    if not images or not isinstance(images[0], str):
        raise ValueError("the photo came back empty. Press Make another AI photo to try again.")
    return {"image": images[0]}
