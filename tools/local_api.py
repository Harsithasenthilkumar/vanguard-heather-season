"""Local test API for the website: runs the real Lambda handler, with DynamoDB and Bedrock swapped for fakes.

No AWS account or credits needed. From the repo root:  python tools/local_api.py
Then in web/.env.local set  VITE_API_URL=http://127.0.0.1:8787  and run  npm run dev  in web/.
The AI motif is always the same heart and the "AI photo" just sends the preview back. Real AI needs the deployed API.
"""

import io
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
import os

os.environ.update(PHOTO_MODEL_ID="fake", DESIGN_MODEL_ID="fake", MOTIF_MODEL_ID="fake")
import handler


class Table:
    items = {}

    def put_item(self, Item):
        self.items[Item["id"]] = Item

    def get_item(self, Key):
        return {"Item": self.items[Key["id"]]} if Key["id"] in self.items else {}


HEART = [
    "..##...##..",
    ".####.####.",
    "###########",
    "###########",
    ".#########.",
    "..#######..",
    "...#####...",
    "....###....",
    ".....#.....",
    "...........",
    "...........",
]


class Nova:
    def converse(self, **kw):
        text = json.dumps({"name": "Cocoa Heart", "why": "A warm heart for cosy evenings at home.", "rows": HEART})
        return {"output": {"message": {"content": [{"text": text}]}}}


class Stability:  # sends the preview straight back, so the photo slot fills without Bedrock
    def invoke_model(self, modelId, body):
        data = {"images": [json.loads(body)["image"]], "finish_reasons": [None], "seeds": [1]}
        return {"body": io.BytesIO(json.dumps(data).encode())}


handler._table, handler._bedrock_text, handler._bedrock = Table(), Nova(), Stability()


def _png_heart() -> str:
    """A 256x256 navy heart on white, as base64 PNG, standing in for Stability's drawing."""
    import base64 as b64
    import struct
    import zlib

    size, raw = 256, bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            u, v = (x - 128) / 90, (110 - y) / 90
            inside = (u * u + v * v - 1) ** 3 - u * u * v**3 <= 0
            raw += bytes((30, 40, 75) if inside else (255, 255, 255))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b"")
    return b64.b64encode(png).decode()


class StableCore:  # draws the same heart whatever the subject
    def invoke_model(self, modelId, body):
        data = {"images": [_png_heart()], "finish_reasons": [None], "seeds": [1]}
        return {"body": io.BytesIO(json.dumps(data).encode())}


handler._bedrock_picture = StableCore()

ROUTES = [
    ("GET", r"/options$", "GET /options", None),
    ("GET", r"/quiz$", "GET /quiz", None),
    ("POST", r"/quiz$", "POST /quiz", None),
    ("POST", r"/design$", "POST /design", None),
    ("POST", r"/designs$", "POST /designs", None),
    ("GET", r"/designs/([^/]+)$", "GET /designs/{id}", "id"),
    ("POST", r"/calc/([^/]+)$", "POST /calc/{tool}", "tool"),
    ("POST", r"/photo$", "POST /photo", None),
    ("POST", r"/ai-motif$", "POST /ai-motif", None),
    ("POST", r"/motif-picture$", "POST /motif-picture", None),
]


class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "content-type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _go(self, method):
        path = self.path.split("?")[0]
        for m, pattern, key, param in ROUTES:
            found = re.search(pattern, path)
            if m == method and found:
                body = self.rfile.read(int(self.headers.get("content-length") or 0)).decode() or None
                event = {"routeKey": key, "body": body, "pathParameters": {param: found.group(1)} if param else None}
                out = handler.lambda_handler(event, None)
                self.send_response(out["statusCode"])
                self._cors()
                self.send_header("content-type", "application/json")
                self.end_headers()
                self.wfile.write(out["body"].encode())
                return
        self.send_response(404)
        self._cors()
        self.end_headers()

    def do_GET(self):
        self._go("GET")

    def do_POST(self):
        self._go("POST")

    def log_message(self, *a):
        pass


print("Local API on http://127.0.0.1:8787  (Ctrl+C to stop)")
ThreadingHTTPServer(("127.0.0.1", 8787), H).serve_forever()
