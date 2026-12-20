"""The HTTP routes that need no AWS: quiz, both garments, options, size charts."""

import json

import handler
from engine import sizes
from engine.models import DesignRequest

MOCK = json.load(open("docs/mock_request.json"))


def call(route, body=None):
    out = handler.lambda_handler({"routeKey": route, "body": json.dumps(body) if body is not None else None}, None)
    return out["statusCode"], json.loads(out["body"])


def test_quiz_questions_and_result():
    status, questions = call("GET /quiz")
    assert status == 200 and "women" in questions["sets"]
    status, out = call(
        "POST /quiz",
        {
            "for": "me",
            "fit": "men",
            "skill": "beginner",
            "answers": {f"q{n}": 1 for n in range(3, 10)},
            "size": "L",
            "seed": 4,
        },
    )
    assert status == 200 and out["personality"]["name"]
    assert call("POST /design", out["request"])[0] == 200


def test_bad_quiz_is_a_400():
    status, body = call("POST /quiz", {"fit": "women"})
    assert status == 400 and body["error"]


def test_drop_design_route():
    body = {
        "garment": "drop",
        "group": "kids",
        "size": "5-6y",
        "ease_cm": 8,
        "gauge": {"sts": 22, "rows": 30},
        "colours": ["#222c48", "#f0dcc3"],
        "motif": "snowflake",
        "scale": "S",
        "level": "beginner",
        "neckline": "boat",
        "placement": "centre",
    }
    status, out = call("POST /design", body)
    assert status == 200 and out["garment"] == "drop" and out["places"]


def test_yoke_design_says_its_garment():
    assert call("POST /design", MOCK)[1]["garment"] == "yoke"


def test_yoke_neckline_can_be_swapped():
    status, out = call("POST /design", MOCK | {"neck": "turtle"})
    neck_steps = next(s["steps"] for s in out["instructions"] if s["section"] == "Neck")
    assert status == 200 and any("folds down" in step for step in neck_steps)
    assert DesignRequest.from_dict(MOCK).neck is None
    assert call("POST /design", MOCK | {"neck": "cowl"})[0] == 400


def test_options_offer_sizes_necklines_and_placements():
    _, opts = call("GET /options")
    assert [s["key"] for s in opts["sizes"]["kids"]][0] == "0-4m"
    assert "XXS" not in [s["key"] for s in opts["sizes"]["women"]]
    assert opts["necklines"]["boat"]["groups"] == ["women", "kids"]
    assert set(opts["placements"]) == {"chest", "centre", "back", "sleeve", "hem", "scattered"}


def test_size_chart_values_match_the_craft_yarn_council():
    assert sizes.find("women", "M").chest == 94  # 91.5 to 96.5 cm
    assert sizes.find("men", "L").cross_back == 45  # 44.5 to 45.5 cm
    assert sizes.find("kids", "3-4y").chest == 58.5
    assert sizes.find("women", "M").length == 43.5 + 15
    assert sizes.nearest("men", 100).key == "M"
