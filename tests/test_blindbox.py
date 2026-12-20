"""Blind-box quiz: any set of answers gives a knittable sweater that follows the rules."""

import random

import pytest

from engine import blindbox, sizes
from engine.api import contrast
from engine.design import design
from engine.quiz_data import FOLLOW_UPS, PALETTES

ANSWERS = {f"q{n}": 0 for n in range(3, 10)}
BASE = {"for": "friend", "fit": "women", "skill": "intermediate", "answers": ANSWERS, "size": "M", "seed": 1}


def random_quiz(r: random.Random) -> dict:
    fit = r.choice(["women", "men", "unisex"])
    qset = r.choice(["women", "men"]) if fit == "unisex" else fit
    obsessions = {}
    for key in r.sample(list(FOLLOW_UPS), r.randint(0, 3)):
        if key == "sports":
            obsessions[key] = {"sport": r.choice(FOLLOW_UPS[key]["sport"]), "number": r.choice(["", "7"])}
        elif key == "pet":
            obsessions[key] = {
                "kind": r.choice(["dog", "cat"]),
                "breed": r.choice(["", "pug"]),
                "colour": r.choice(["", "fawn"]),
                "name": r.choice(["", "Bruno"]),
            }
        else:
            field, options = next(iter(FOLLOW_UPS[key].items()))
            obsessions[key] = {field: r.choice(options)}
    group = "men" if qset == "men" else "women"
    return {
        "for": r.choice(["me", "friend"]),
        "fit": fit,
        "set": qset,
        "skill": r.choice(["beginner", "expert"]),
        "answers": {f"q{n}": r.randint(0, 3) for n in range(3, 10)},
        "obsessions": obsessions,
        "size": r.choice([s.key for s in sizes.CHARTS[group]]),
        "build": "broad",
        "seed": r.randint(0, 99),
    }


@pytest.mark.parametrize("n", range(300))
def test_any_answers_give_a_knittable_sweater(n):
    data = random_quiz(random.Random(n))
    out = blindbox.build(data)
    design(out["request"])  # raises if the engine can't make it
    if data["fit"] == "men":
        assert out["request"].get("style") not in ("women-ruffle", "women-balloon")
        assert out["request"]["motif"] != "hearts"
        assert out["request"].get("neckline") not in ("boat", "square", "scoop")
    assert out["personality"]["name"] and out["personality"]["quote"] and len(out["personality"]["palette"]) == 2


def test_same_seed_same_sweater_and_show_me_another_can_differ():
    assert blindbox.build(BASE) == blindbox.build(BASE)
    results = {str(blindbox.build(BASE | {"seed": s})["request"]) for s in range(10)}
    assert len(results) > 1


def test_words_fit_who_it_is_for():
    me = blindbox.build(BASE | {"for": "me"})["personality"]["why"]
    friend = blindbox.build(BASE)["personality"]["why"]
    assert any("your" in line for line in me) and not any("their" in line for line in me)
    assert any(" her " in f" {line} " for line in friend)


def test_jersey_number_goes_big_on_the_back():
    out = blindbox.build(BASE | {"obsessions": {"sports": {"sport": "football", "number": "10"}}})
    assert out["request"]["motif"] == {"text": "10"}
    assert out["request"]["garment"] == "drop" and out["request"]["placement"] == "back"


def test_a_note_goes_to_the_ai_designer():
    out = blindbox.build(BASE | {"note": "snowy mountains please"})
    assert out["ai_answers"]["wish"] == "snowy mountains please"


def test_a_beginner_keeps_their_phrase_by_getting_the_flat_sweater():
    out = blindbox.build(BASE | {"skill": "beginner", "obsessions": {"pet": {"kind": "dog", "name": "Bruno"}}})
    assert out["request"]["motif"] == {"text": "BRUNO'S MOM"} and out["request"]["garment"] == "drop"


def test_every_palette_is_readable():
    for palettes in PALETTES.values():
        for p in palettes:
            assert contrast(p.pattern, p.background) >= 3, p.name


@pytest.mark.parametrize(
    "bad",
    [
        {"fit": "alien"},
        {"for": "boss"},
        {"skill": "pro"},
        {"size": "XXS"},
        {"answers": {"q3": 9}},
        {"obsessions": {"knitting": {}}},
        {"note": "x" * 200},
        {"obsessions": {"sports": {"number": "12345"}}},
        {"obsessions": {"pet": {"name": "B4d!"}}},
    ],
)
def test_bad_quiz_answers_explain_themselves(bad):
    with pytest.raises(ValueError):
        blindbox.build(BASE | bad)


def test_questions_list_both_sets():
    q = blindbox.questions()
    assert len(q["sets"]["women"]) == len(q["sets"]["men"]) == 7
    assert all(len(item["options"]) == 4 for item in q["sets"]["women"])
