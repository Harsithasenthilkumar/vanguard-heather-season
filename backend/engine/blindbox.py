"""Blind-box quiz: answers about how someone lives become a one-of-a-kind, knittable sweater.

Every answer adds points to six traits. Each part of the sweater (garment, style or neckline, palette,
motif, placement) is picked at random from its 3 best matches, so "show me another" gives a different
sweater that still suits them. The result is always checked by the engine before it's returned.
"""

from __future__ import annotations

import random
import re
from collections.abc import Iterator
from typing import Any

from . import motifs, sizes
from .design import design
from .drop import NECKLINES
from .lettering import ALLOWED, MAX_TEXT_LENGTH
from .quiz_data import (
    BUILDS,
    EASE_BONUS,
    FOLLOW_UPS,
    GARMENT_FIT,
    GENERAL_SPORT,
    NECKLINE_FIT,
    NOT_FOR_MEN,
    OBSESSIONS,
    PALETTES,
    PET_LINES,
    PLACEMENT_FIT,
    PRONOUNS,
    QUESTIONS,
    QUOTES,
    SKILL,
    SPORT_IDEAS,
    TRAIT_WORDS,
    TRAITS,
    WINTER_MOTIF_FIT,
    WINTER_SUBJECTS,
    YOKE_STYLE_FIT,
    Palette,
)
from .styles import STYLES

DEFAULT_GAUGE = {"sts": 22, "rows": 30}
DROP_EASE = {"women": 15.0, "men": 15.0}
MAX_NOTE = 160
NAME = re.compile(r"^[A-Za-z][A-Za-z '\-]{0,15}$")


def questions() -> dict[str, Any]:
    """Everything the website needs to show the quiz."""
    return {
        "sets": {
            group: [{"id": q.id, "title": q.title, "options": [o.label for o in q.options]} for q in qs]
            for group, qs in QUESTIONS.items()
        },
        "pronouns": PRONOUNS,
        "skill": {"title": SKILL[0], "options": SKILL[1]},
        "obsessions": FOLLOW_UPS,
        "sizes": {group: [s.key for s in sizes.CHARTS[group]] for group in ("women", "men")},
        "builds": list(BUILDS),
    }


def _scores(fit: str, answers: dict[str, Any]) -> dict[str, float]:
    points = dict.fromkeys(TRAITS, 0.0)
    for q in QUESTIONS[fit]:
        choice = answers.get(q.id)
        if not isinstance(choice, int) or isinstance(choice, bool) or not 0 <= choice < len(q.options):
            raise ValueError(f"answer {q.id} must be a number from 0 to {len(q.options) - 1}")
        for trait, value in q.options[choice].traits.items():
            points[trait] += value
    return points


def _ranked(options: dict[str, dict[str, float]], points: dict[str, float], banned: set[str]) -> list[str]:
    scored = {key: sum(points[t] * w for t, w in fit.items()) for key, fit in options.items() if key not in banned}
    return sorted(scored, key=lambda k: -scored[k])


def _pick(rng: random.Random, ranked: list[str], top: int = 3) -> str:
    return rng.choice(ranked[:top])


def _line_ok(text: str) -> bool:
    return len(text) <= MAX_TEXT_LENGTH and all(ch in ALLOWED for ch in text.upper())


def _hero(rng: random.Random, obsessions: dict[str, Any], fit: str) -> tuple[str, dict[str, Any], str]:
    """One hero element from the obsessions: ("line", {"text"}, why) or ("ai", {answers}, why). Never both."""
    key = rng.choice(sorted(obsessions))
    info = obsessions[key] if isinstance(obsessions[key], dict) else {}
    want_line = False  # the AI draws the motif; only a number or a pet's name is knitted as words

    if key == "sports":
        number = str(info.get("number") or "").strip()
        if number:
            if not (number.isdigit() and len(number) <= 3):
                raise ValueError("a lucky or jersey number must be 1 to 3 digits")
            return "line", {"text": number}, f"Their number {number}, like on a jersey."
        doodle, lines = SPORT_IDEAS.get(str(info.get("sport")), GENERAL_SPORT)
        if want_line:
            return "line", {"text": rng.choice(lines)}, "A line for their favourite sport."
        return "ai", {"draw": doodle}, f"A little {doodle.removeprefix('a ')} doodle for their favourite sport."

    if key == "pet":
        kind = str(info.get("kind") or "other")
        breed, colour = str(info.get("breed") or "").strip()[:30], str(info.get("colour") or "").strip()[:20]
        name = str(info.get("name") or "").strip()
        if name and not NAME.match(name):
            raise ValueError("pet name: letters only, up to 16 characters")
        if breed and colour:
            return "ai", {"draw": f"face of a {colour} {breed}"[:40]}, f"Their {colour} {breed}, as a knitted face."
        if name:
            parent = {"women": "MOM", "men": "DAD"}.get(fit, "HUMAN")
            text = f"{name.upper()}'S {parent}"
            if _line_ok(text):
                return "line", {"text": text}, f"For {name}'s favourite person."
        if want_line:
            return "line", {"text": PET_LINES.get(kind, "PET PARENT")}, "For a proud pet parent."
        return "ai", {"draw": f"a simple {kind if kind != 'other' else 'paw print'} doodle"}, "A doodle of their pet."

    doodle, lines, extra = OBSESSIONS[key]
    sub = str(next(iter(info.values()), "")) if info else ""
    choices = (extra[sub],) if sub in extra else lines
    if want_line:
        return "line", {"text": rng.choice(choices)}, f"A line for their love of {key}."
    return "ai", {"draw": doodle}, f"A {doodle} doodle for their love of {key}."


def _pronouns(line: str, words: dict[str, str]) -> str:
    return re.sub(r"\b(their|Their)\b", lambda m: words[m.group(1)], line)


def _palette(rng: random.Random, top: str, fit: str) -> Palette:
    options = [p for p in PALETTES[top] if not (fit == "men" and p.pastel)]
    return rng.choice(options)


def build(data: dict[str, Any]) -> dict[str, Any]:
    for_whom = data.get("for")
    if for_whom not in ("me", "friend"):
        raise ValueError("for must be me or friend")
    fit = data.get("fit")
    if fit not in ("women", "men", "unisex"):
        raise ValueError("fit must be women, men or unisex")
    question_set = data.get("set", fit) if fit == "unisex" else fit
    if question_set not in QUESTIONS:
        raise ValueError("set must be women or men")
    level = data.get("skill")
    if level not in SKILL[1]:
        raise ValueError(f"skill must be one of: {', '.join(SKILL[1])}")
    answers = data.get("answers")
    if not isinstance(answers, dict):
        raise ValueError('answers must be an object like {"q3": 0, ...}')
    obsessions = data.get("obsessions") or {}
    if not isinstance(obsessions, dict) or set(obsessions) - set(FOLLOW_UPS):
        raise ValueError(f"obsessions can be: {', '.join(FOLLOW_UPS)}")
    note = str(data.get("note") or "").strip()
    if len(note) > MAX_NOTE:
        raise ValueError(f"the note can be at most {MAX_NOTE} characters")
    size_group: sizes.Group = "men" if question_set == "men" else "women"
    size = sizes.find(size_group, str(data.get("size")))
    build_ease = BUILDS.get(str(data.get("build")), 0.0) if size_group == "men" else 0.0
    seed = data.get("seed", 0)
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be a whole number")

    rng = random.Random(seed)
    points = _scores(question_set, answers)
    order = sorted(TRAITS, key=lambda t: -points[t])
    top, second = order[0], order[1]
    banned = NOT_FOR_MEN if fit == "men" else set()
    palette = _palette(rng, top, fit)

    hero = _hero(rng, obsessions, fit) if obsessions else None
    ai_answers: dict[str, str] | None = None
    if note:
        ai_answers = {"wish": note[:40], **({"also": hero[1].get("draw", hero[1].get("text", ""))} if hero else {})}
    elif hero and hero[0] == "ai":
        ai_answers = {"draw": hero[1]["draw"]}

    wish = re.sub(r"[^A-Za-z0-9 '\-,.&]", "", note).strip()[:60]
    subject = (
        wish if len(wish) >= 2 else (hero[1]["draw"] if hero and hero[0] == "ai" else rng.choice(WINTER_SUBJECTS[top]))
    )
    is_words = bool(hero and hero[0] == "line" and not note)

    library = [m for m in motifs.library() if m != motifs.BORDER_NAME]
    winter = [m for m in _ranked(WINTER_MOTIF_FIT, points, banned) if m in library] or library
    fallback_motif = winter[0]

    def candidates() -> Iterator[tuple[dict[str, Any], list[str]]]:
        garments = _ranked(GARMENT_FIT, points, set())
        first = _pick(rng, garments, 2)
        if hero and hero[0] == "line" and hero[1]["text"].isdigit():
            first = "drop"  # a jersey number belongs big on the back
        garment_order = [first] + [g for g in garments if g != first]
        motif_options: list[tuple[Any, str]] = []
        if hero and hero[0] == "line" and not note:
            motif_options.append(({"text": hero[1]["text"]}, hero[2]))
        motif_options += [(m, f"A {m} motif for their {top} side.") for m in winter[:3]]
        for motif, why_motif in motif_options:
            for garment in garment_order:
                for bands, scale in ((3, "S"), (1, "S")):
                    yield _request(rng, garment, motif, bands, scale, why_motif)

    def _request(
        rng: random.Random, garment: str, motif: Any, bands: int, scale: str, why_motif: str
    ) -> tuple[dict[str, Any], list[str]]:
        ease_bonus = EASE_BONUS.get(top, 0) + build_ease
        common = {
            "gauge": DEFAULT_GAUGE,
            "colours": [palette.pattern, palette.background],
            "motif": motif,
            "scale": scale,
            "level": level,
        }
        why = [f"{palette.name}: {palette.pattern_meaning}, and {palette.background_meaning}.", why_motif]
        if garment == "yoke":
            style_key = _pick(rng, _ranked(YOKE_STYLE_FIT[fit], points, banned))
            style = STYLES[style_key]
            why.insert(0, f"A round-yoke {style.label.lower()} sweater, because their {top} side wants it.")
            return (
                {
                    **common,
                    "garment": "yoke",
                    "style": style_key,
                    "chest_cm": size.chest,
                    "bands": bands,
                    "ease_cm": max(0.0, style.default_ease_cm + ease_bonus),
                },
                why,
            )
        group = "men" if size_group == "men" else "women"
        allowed = {k: v for k, v in NECKLINE_FIT.items() if group in NECKLINES[k].groups}
        neckline = _pick(rng, _ranked(allowed, points, banned))
        placement = (
            "back"
            if isinstance(motif, dict) and str(motif.get("text", "")).isdigit()
            else _pick(rng, _ranked(PLACEMENT_FIT, points, banned))
        )
        if isinstance(motif, dict) and "text" in motif and placement in ("hem", "scattered", "sleeve", "chest"):
            placement = "centre" if placement != "back" else placement  # a phrase reads best once, big
        why.insert(
            0, f"A relaxed drop-shoulder sweater with a {NECKLINES[neckline].label.lower()}, for their {top} side."
        )
        why.append(
            f"The design goes {placement if placement != 'centre' else 'in the centre'}, stitched on after knitting."
        )
        return (
            {
                **common,
                "garment": "drop",
                "group": group,
                "size": size.key,
                "neckline": neckline,
                "placement": placement,
                "ease_cm": max(0.0, DROP_EASE[group] + ease_bonus),
            },
            why,
        )

    for request, why in candidates():
        try:
            design(request)
        except ValueError:
            continue
        if ai_answers:
            why.append(
                "Your note went to our AI designer, which draws the motif."
                if note
                else "Our AI designer draws the doodle; the engine checks it can be knitted."
            )
        why = [_pronouns(line, PRONOUNS["me" if for_whom == "me" else fit]) for line in why]
        total = sum(points.values()) or 1
        return {
            "request": request,
            "ai_answers": ai_answers,
            "picture_subject": None if is_words else subject,
            "fallback_motif": fallback_motif,
            "personality": {
                "name": f"{TRAIT_WORDS[second][0]} {TRAIT_WORDS[top][1]}",
                "blend": [
                    {"trait": t, "label": TRAIT_WORDS[t][0], "percent": round(100 * points[t] / total)}
                    for t in (top, second)
                ],
                "palette": [
                    {"hex": palette.pattern, "meaning": palette.pattern_meaning},
                    {"hex": palette.background, "meaning": palette.background_meaning},
                ],
                "why": why,
                "quote": QUOTES[top],
                "motif_line": 2,  # which "why" line is about the motif, so the website can swap it
            },
            "seed": seed,
        }
    raise ValueError("couldn't make a knittable sweater from these answers. Try another size or skill level.")
