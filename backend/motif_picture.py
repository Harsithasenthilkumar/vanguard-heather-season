"""An AI-drawn motif picture: Amazon Nova 2 Lite draws a bold, flat icon as an SVG on Amazon Bedrock.

(Every text-to-image model on Bedrock is Legacy or in preview, so the drawing is made as SVG code by the
same active model that designs motifs.) The website draws the SVG, traces it into a grid of stitches, and
the engine checks that grid like any other motif before anyone sees a pattern.
"""

from __future__ import annotations

import os
import re
from typing import Any

SUBJECT = re.compile(r"^[A-Za-z0-9 '\-,.&]{2,60}$")
MAX_SVG_CHARS = 30_000
INK = "#1b2a41"
SVG_BLOCK = re.compile(r"<svg\b.*?</svg>", re.IGNORECASE | re.DOTALL)
# Anything that could run code or fetch something is refused (the browser only shows it as an image anyway).
UNSAFE = re.compile(
    r"<script|<foreignObject|<image\b|\son\w+\s*=|href\s*=|url\(|<!ENTITY|<style|\bstyle\s*=",
    re.IGNORECASE,
)
SHAPE_TAG = re.compile(r"<(path|circle|ellipse|polygon|polyline|rect)\b[^>]*>", re.IGNORECASE)
WHITE_FILL = re.compile(r'\bfill\s*=\s*["\'](?:#fff(?:fff)?|white)["\']', re.IGNORECASE)

SYSTEM = "You are an icon designer. You answer with SVG code only, no explanation."


def build_prompt(subject: str) -> str:
    return (
        f"Draw a simple flat icon that represents {subject} as an SVG. If it is an idea, a feeling or a genre "
        "rather than a thing, draw one clear object that stands for it (for example a magnifying glass for "
        "mystery, a mug for cosy evenings). Draw the whole object as people usually picture it, seen straight on, "
        "and symmetrical when the object is. It must not look like a letter, a number or a logo. It will be knitted "
        "on a grid of only about 15 by 15 stitches, so draw a bold solid silhouette, like a cookie-cutter shape: no "
        "small inner details, every part at least 12 units thick, any hole inside the shape at least 15 units wide, "
        "and keep all drawing inside coordinates 12 to 88 so edges never clip.\n"
        'Rules: <svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">; '
        'first a white background '
        '<rect width="100" height="100" fill="#ffffff"/>; then the drawing using ONLY solid filled shapes in '
        f'fill="{INK}" (path, circle, ellipse, rect, polygon). Make one bold, chunky silhouette that fills most of '
        "the inner square and is still recognisable when shrunk to 15 x 15 pixels. Use white shapes on top only for "
        "a few big details such as eyes. No text, no gradients, no strokes thinner than 6, no images, no styles, no "
        "scripts. Original design: no logos or well-known characters.\nReply with the SVG code only."
    )


def picture_request(data: dict[str, Any]) -> str:
    subject = data.get("subject")
    if not isinstance(subject, str) or not SUBJECT.match(subject.strip()):
        raise ValueError('subject must be a short description, like "a sleeping fox" (letters only, 60 characters)')
    return build_prompt(subject.strip())


def _has_foreground(svg: str) -> bool:
    for match in SHAPE_TAG.finditer(svg):
        tag = match.group(0)
        if match.group(1).lower() == "rect" and WHITE_FILL.search(tag):
            continue
        return True
    return False


def clean_svg(text: str) -> str:
    found = SVG_BLOCK.search(text)
    if not found:
        raise ValueError("the AI drawing didn't come out right. Try again.")
    svg = found.group(0)
    if len(svg) > MAX_SVG_CHARS or UNSAFE.search(svg) or not _has_foreground(svg):
        raise ValueError("the AI drawing didn't come out right. Try again.")
    return svg


def generate(client: Any, data: dict[str, Any]) -> dict[str, Any]:
    """Returns {"svg": "<svg ...>"}. Raises ValueError when the drawing can't be used."""
    prompt = picture_request(data)
    last_error: ValueError | None = None
    for _ in range(2):
        response = client.converse(
            modelId=os.environ["MOTIF_MODEL_ID"],
            system=[{"text": SYSTEM}],
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": 3000, "temperature": 0.3},
        )
        parts = response.get("output", {}).get("message", {}).get("content", [])
        text = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
        try:
            return {"svg": clean_svg(text)}
        except ValueError as e:
            last_error = e
    raise last_error or ValueError("the AI drawing didn't come out right. Try again.")
