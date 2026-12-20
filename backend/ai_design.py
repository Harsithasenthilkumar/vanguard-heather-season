"""AI-designed motif from the quiz answers, using Amazon Nova 2 Lite on Bedrock.

For people who can't decide: the AI reads their answers and draws a new motif. The engine then
tidies it (aimotif.tidy) and, when it's used in /design, checks fit, gauge and floats like any motif.
"""

from __future__ import annotations

import json
import os
from typing import Any

from engine import aimotif
from engine.models import LEVELS
from engine.styles import STYLES

MAX_ANSWERS = 10
MAX_ANSWER_LENGTH = 40

SYSTEM = (
    "You design small two-colour Fair Isle knitting motifs for a winter sweater yoke. "
    "You answer with JSON only, no other text."
)


def _clean_answers(value: Any) -> dict[str, str]:
    if not isinstance(value, dict) or not value or len(value) > MAX_ANSWERS:
        raise ValueError(f"answers must be an object with 1 to {MAX_ANSWERS} quiz answers")
    answers: dict[str, str] = {}
    for key, answer in value.items():
        if not isinstance(key, str) or not isinstance(answer, str):
            raise ValueError("each quiz answer must be text")
        if len(key) > MAX_ANSWER_LENGTH or len(answer) > MAX_ANSWER_LENGTH:
            raise ValueError(f"quiz answers must be {MAX_ANSWER_LENGTH} characters or less")
        answers[key] = answer
    return answers


DROP_STYLE = "drop"  # the flat, drop-shoulder garment has no yoke style
TRY_TEMPERATURES = (0.6, 0.85, 1.0)  # up to three tries, each a little more varied


def _garment_words(style: str) -> str:
    return "relaxed drop-shoulder" if style == DROP_STYLE else STYLES[style].label.lower()


def build_prompt(answers: dict[str, str], level: str, style: str) -> str:
    quiz = "\n".join(f"- {key}: {answer}" for key, answer in answers.items())
    limit = LEVELS[level].float_limit
    return (
        f"Quiz answers from someone choosing a {_garment_words(style)} sweater:\n{quiz}\n\n"
        "Design ONE new motif inspired by these answers.\n"
        f"Rules: exactly {aimotif.SIZE} rows of exactly {aimotif.SIZE} characters, using only # (pattern colour) "
        "and . (background). About a third to a half of all the characters should be #: not a thin outline, "
        "not a solid block. Make it symmetric left to right, with bold connected shapes and no lone single #. "
        f"Try to avoid more than {limit} of the same character in a row. No letters or words. "
        "No logos, brand marks, real people or well-known characters: make it original.\n"
        'Answer as JSON: {"name": "2 to 4 word name", "why": "one sentence linking the motif to their answers", '
        '"rows": ["...", ...]}'
    )


def _parse(text: str) -> dict[str, Any]:
    start, end = text.find("{"), text.rfind("}")
    try:
        data = json.loads(text[start : end + 1]) if start != -1 and end > start else None
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("rows"), list):
        raise ValueError("the AI design didn't come out right. Press Generate again.")
    if not isinstance(data.get("name"), str) or not isinstance(data.get("why"), str):
        raise ValueError("the AI design didn't come out right. Press Generate again.")
    return data


def design(client: Any, data: dict[str, Any]) -> dict[str, Any]:
    """Returns {"name", "why", "rows"}; send rows to /design as motif {"ai": rows}."""
    answers = _clean_answers(data.get("answers"))
    level, style = data.get("level"), data.get("style")
    if level not in LEVELS:
        raise ValueError("level must be beginner, intermediate or expert")
    if style not in STYLES and style != DROP_STYLE:
        raise ValueError(f"style must be one of: {', '.join([*STYLES, DROP_STYLE])}")
    prompt = build_prompt(answers, level, style)
    last_error: ValueError | None = None
    # Each try is a little more adventurous, and hears why the last one was refused, so it doesn't repeat it.
    for temperature in TRY_TEMPERATURES:
        note = f"\n\nYour last design was refused: {last_error} Fix that this time." if last_error else ""
        response = client.converse(
            modelId=os.environ["DESIGN_MODEL_ID"],
            system=[{"text": SYSTEM}],
            messages=[{"role": "user", "content": [{"text": prompt + note}]}],
            inferenceConfig={"maxTokens": 800, "temperature": temperature},
        )
        parts = response.get("output", {}).get("message", {}).get("content", [])
        text = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
        try:
            drawn = _parse(text)
            rows = aimotif.as_rows(aimotif.tidy([str(r) for r in drawn["rows"]]))
            return {"name": drawn["name"][:40], "why": drawn["why"][:200], "rows": rows}
        except ValueError as e:
            last_error = e
    raise last_error or ValueError("the AI design didn't come out right. Press Generate again.")
