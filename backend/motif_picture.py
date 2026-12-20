"""An AI-drawn motif picture, made with Stability AI's Stable Image Core on Amazon Bedrock.

The model draws a bold, flat, two-colour icon of the subject. The website turns the picture into a grid
of stitches, and the engine checks that grid like any other motif before anyone sees a pattern.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

SUBJECT = re.compile(r"^[A-Za-z0-9 '\-,.&]{2,60}$")
MAX_SEED = 4294967295
NEGATIVE_PROMPT = (
    "text, letters, words, numbers, photo, realistic, 3d, shading, gradient, shadow, thin lines, outline only, "
    "frame, border, background pattern, scenery, multiple objects, logo, watermark, colours"
)


def build_prompt(subject: str) -> str:
    return (
        f"A simple flat icon of {subject}, one bold solid silhouette in dark navy on a plain white background, "
        "centred and filling most of the square, chunky simple shapes with few details, clear outline shape, "
        "like a cross-stitch or Fair Isle knitting motif, original design"
    )


def picture_request(data: dict[str, Any]) -> dict[str, Any]:
    subject = data.get("subject")
    if not isinstance(subject, str) or not SUBJECT.match(subject.strip()):
        raise ValueError('subject must be a short description, like "a sleeping fox" (letters only, 60 characters)')
    seed = data.get("seed", 0)
    if not isinstance(seed, int) or isinstance(seed, bool) or not 0 <= seed <= MAX_SEED:
        raise ValueError("seed must be a whole number from 0 to 4294967295")
    return {
        "prompt": build_prompt(subject.strip()),
        "negative_prompt": NEGATIVE_PROMPT,
        "aspect_ratio": "1:1",
        "output_format": "png",
        "seed": seed,
    }


def generate(client: Any, data: dict[str, Any]) -> dict[str, Any]:
    """Returns {"image": base64 png}. Raises ValueError when the model refuses."""
    response = client.invoke_model(modelId=os.environ["MOTIF_MODEL_ID"], body=json.dumps(picture_request(data)))
    body = json.loads(response["body"].read())
    reason = (body.get("finish_reasons") or [None])[0]
    if reason is not None:
        raise ValueError(f"the AI couldn't draw that ({reason}). Try describing it another way.")
    return {"image": body["images"][0]}
