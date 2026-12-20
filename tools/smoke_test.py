"""Smoke test for the Heather Season API: calls every route once and prints PASS or FAIL for each.

    python tools/smoke_test.py http://127.0.0.1:8787          # local, free
    python tools/smoke_test.py <ApiUrl> --ai                   # also the AI routes (costs a few cents each)

Exit code 0 when everything passed, 1 when anything failed. Needs: pip install requests
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parent.parent
MOCK = json.loads((ROOT / "docs" / "mock_request.json").read_text())
STYLE_PICTURE = ROOT / "web" / "public" / "styles" / "men-crew.png"
NECKLINES = {"boat", "crew", "mock", "scoop", "square", "turtle", "v"}
TIMEOUT = 40  # the AI routes can take up to 29 seconds
COLOURS = ["#222c48", "#f0dcc3"]


class Smoke:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")
        self.saved_id: str | None = None
        self.results: list[bool] = []

    def call(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, Any]:
        response = requests.request(method, self.base + path, json=body, timeout=TIMEOUT)
        try:
            return response.status_code, response.json()
        except ValueError:
            return response.status_code, None

    def check(self, name: str, test: Callable[[], str]) -> None:
        start = time.perf_counter()
        try:
            detail = test()
            ok = True
        except Exception as e:  # any failure, including timeouts and bad JSON, is a FAIL with its reason
            detail, ok = f"{type(e).__name__}: {e}", False
        seconds = time.perf_counter() - start
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail} ({seconds:.1f} s)")
        self.results.append(ok)


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def status(got: int, wanted: int, body: Any) -> None:
    expect(got == wanted, f"expected {wanted}, got {got} {body}")


def picture_b64() -> str:
    return base64.b64encode(STYLE_PICTURE.read_bytes()).decode()


def checks(s: Smoke, with_ai: bool) -> list[tuple[str, Callable[[], str]]]:
    def options() -> str:
        code, o = s.call("GET", "/options")
        status(code, 200, o)
        expect(len(o["styles"]) == 9, f"{len(o['styles'])} styles, expected 9")
        expect(len(o["motifs"]) >= 14, f"{len(o['motifs'])} motifs, expected at least 14")
        expect(o["sizes"]["kids"][0]["key"] == "0-4m", "kids sizes should start at 0-4m")
        expect(set(o["necklines"]) == NECKLINES, f"necklines are {sorted(o['necklines'])}")
        return f"{len(o['styles'])} styles, {len(o['motifs'])} motifs, {len(o['necklines'])} necklines"

    def yoke_design() -> str:
        code, d = s.call("POST", "/design", MOCK)
        status(code, 200, d)
        expect(d["garment"] == "yoke" and d["bands"], "no yoke bands")
        expect(len(d["instructions"]) == 8, f"{len(d['instructions'])} sections, expected 8")
        return f"{len(d['bands'])} bands, {d['counts']['yoke_end']} stitches at the yoke end"

    def bad_input() -> str:
        code, e = s.call("POST", "/design", {**MOCK, "chest_cm": 5})
        status(code, 400, e)
        expect(bool(e and e.get("error")), "no error message")
        return f"refused politely: {e['error']}"

    def save() -> str:
        code, saved = s.call("POST", "/designs", MOCK)
        status(code, 201, saved)
        s.saved_id = saved["id"]
        return f"saved as {s.saved_id}"

    def load() -> str:
        expect(s.saved_id is not None, "no id (the save check failed)")
        code, loaded = s.call("GET", f"/designs/{s.saved_id}")
        status(code, 200, loaded)
        expect(loaded["request"] == MOCK, "loaded design differs from what was saved")
        return "share link opens the same design"

    def missing() -> str:
        code, body = s.call("GET", "/designs/nope123")
        status(code, 404, body)
        return "unknown link gives 404"

    def calculator() -> str:
        code, c = s.call("POST", "/calc/spread-evenly", {"current": 100, "change": 12})
        status(code, 200, c)
        expect(c["result"] == 112, f"result {c['result']}, expected 112")
        return c["instructions"]

    def drop_design() -> str:
        body = {
            "garment": "drop",
            "group": "kids",
            "size": "0-4m",
            "ease_cm": 8,
            "gauge": {"sts": 22, "rows": 30},
            "colours": COLOURS,
            "motif": "snowflake",
            "scale": "S",
            "level": "beginner",
            "neckline": "crew",
            "placement": "centre",
        }
        code, d = s.call("POST", "/design", body)
        status(code, 200, d)
        expect(d["garment"] == "drop" and len(d["places"]) == 1, "expected one motif place")
        expect(d["counts"]["neck"]["shoulder_opening"] is True, "a newborn's crew neck needs shoulder buttons")
        expect(len(d["instructions"]) == 7, f"{len(d['instructions'])} sections, expected 7")
        return f"newborn drop shoulder, {d['counts']['cast_on']} stitches, shoulder buttons added"

    def quiz_questions() -> str:
        code, q = s.call("GET", "/quiz")
        status(code, 200, q)
        expect(len(q["sets"]["women"]) == 7 and len(q["sets"]["men"]) == 7, "expected 7 questions in each set")
        return "7 + 7 questions"

    def quiz_result() -> str:
        body = {
            "for": "me",
            "fit": "women",
            "skill": "beginner",
            "answers": {f"q{n}": 1 for n in range(3, 10)},
            "size": "M",
            "seed": 1,
        }
        code, out = s.call("POST", "/quiz", body)
        status(code, 200, out)
        expect(bool(out["personality"]["name"]), "no personality name")
        expect(isinstance(out["picture_subject"], str), "no picture subject")
        code2, d = s.call("POST", "/design", out["request"])
        status(code2, 200, d)
        return f"{out['personality']['name']}, AI draws {out['picture_subject']}"

    def motif_picture() -> str:
        code, p = s.call("POST", "/motif-picture", {"subject": "a sleeping fox"})
        status(code, 200, p)
        svg = p["svg"]
        expect(svg.lstrip().lower().startswith("<svg") and svg.rstrip().lower().endswith("</svg>"), "not an SVG")
        Path("smoke_motif.svg").write_text(svg, encoding="utf-8")
        return "saved smoke_motif.svg (open it in a browser)"

    def ai_motif() -> str:
        code, a = s.call(
            "POST", "/ai-motif", {"answers": {"love": "Dogs"}, "level": "beginner", "style": "kids-classic"}
        )
        status(code, 200, a)
        rows = a["rows"]
        expect(1 <= len(rows) <= 11 and all(len(r) == 11 and set(r) <= {"#", "."} for r in rows), "bad rows")
        return f"{a['name']}, {len(rows)} rows"

    def photo(style: str, extra: dict[str, str], file: str) -> Callable[[], str]:
        def run() -> str:
            code, p = s.call("POST", "/photo", {"image": picture_b64(), "style": style, "colours": COLOURS, **extra})
            status(code, 200, p)
            expect(len(p["image"]) > 1000, "photo too short")
            Path(file).write_bytes(base64.b64decode(p["image"]))
            return f"saved {file}"

        return run

    plan = [
        ("GET /options", options),
        ("POST /design (round yoke)", yoke_design),
        ("POST /design (bad input)", bad_input),
        ("POST /designs", save),
        ("GET /designs/{id}", load),
        ("GET /designs/nope123", missing),
        ("POST /calc/spread-evenly", calculator),
        ("POST /design (drop shoulder)", drop_design),
        ("GET /quiz", quiz_questions),
        ("POST /quiz", quiz_result),
    ]
    if with_ai:
        plan += [
            ("POST /motif-picture", motif_picture),
            ("POST /ai-motif", ai_motif),
            ("POST /photo (round yoke)", photo("men-crew", {}, "smoke_photo_yoke.jpg")),
            (
                "POST /photo (drop shoulder)",
                photo("drop-women", {"motif": "snowflake", "placement": "back"}, "smoke_photo_drop.jpg"),
            ),
        ]
    return plan


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke test the Heather Season API.")
    parser.add_argument("base_url", help="the API address, e.g. http://127.0.0.1:8787")
    parser.add_argument("--ai", action="store_true", help="also test the AI routes (costs real credits)")
    args = parser.parse_args()
    smoke = Smoke(args.base_url)
    print(f"Testing {smoke.base}{' with AI' if args.ai else ''}\n")
    for name, test in checks(smoke, args.ai):
        smoke.check(name, test)
    passed = sum(smoke.results)
    failed = len(smoke.results) - passed
    print(f"\n{passed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
