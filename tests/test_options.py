import json

from handler import lambda_handler


def test_options_lists_styles_levels_and_motifs():
    body = json.loads(lambda_handler({"routeKey": "GET /options"}, None)["body"])
    assert len(body["styles"]) == 9 and {s["group"] for s in body["styles"]} == {"women", "men", "kids"}
    assert body["levels"]["beginner"]["float_limit"] == 3
    assert "snowflake" in body["motifs"] and "border" not in body["motifs"]
