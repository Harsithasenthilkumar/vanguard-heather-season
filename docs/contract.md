# Heather Season API contract

This is the agreement between the website and the backend. Don't change it without telling the Lead.
Base URL: the `ApiUrl` from `sam deploy`. The website reads it from `VITE_API_URL`.

## POST /design: make a design

### Request
```json
{
  "chest_cm": 96,
  "ease_cm": 8,
  "gauge": { "sts": 22, "rows": 30 },
  "colours": ["#1F3A5F", "#F2EFE6"],
  "motif": "snowflake",
  "bands": 3,
  "scale": "S",
  "level": "intermediate"
}
```

| Field | Allowed values |
|---|---|
| `chest_cm` | number, 60 to 160 |
| `ease_cm` | number, 0 to 30 (snug +4, relaxed +8, oversized +15) |
| `gauge.sts` | stitches per 10 cm, 10 to 40 |
| `gauge.rows` | rows per 10 cm, 10 to 50 |
| `colours` | exactly 2 different hex colours, `"#RRGGBB"` |
| `motif` | one of three shapes, below |
| `bands` | `1` or `3` |
| `scale` | `"S"`, `"M"` or `"L"` |
| `level` | `"beginner"`, `"intermediate"` or `"expert"` |

`motif` is one of:
- a library name: `"snowflake"`, `"pine"`, `"reindeer"`, `"hearts"`, `"diamonds"`, `"note"`, `"clef"`, `"paw"`, `"bone"`, `"dog"`
- a drawn or picture motif: `{ "custom": ["..#..", ".###.", "#####"] }` (`#` pattern, `.` background, at most 24x24)
- a phrase: `{ "text": "I ♥ MY DOG" }` (at most 24 characters: letters, numbers, spaces and `! ' . , - ? ♥`)

### What each level allows
The website hides anything a level doesn't allow. The backend refuses it too.

| | beginner | intermediate | expert |
|---|---|---|---|
| bands | 1 | 1 or 3 | 1 or 3 |
| scale | S | S, M | S, M, L |
| library motifs | hearts, diamonds, pine, paw | all | all |
| phrase (`text`) | no | yes | yes |
| drawn / picture (`custom`) | no | no | yes |
| longest float | 3 | 5 | 7 |

### Response (200)
See `mock_response.json` for a full real example.
```json
{
  "counts": { "body": 228, "neck": 92, "upper_sleeve": 76, "wrist": 46,
              "underarm": 18, "sleeve_on_hold": 58, "yoke_end": 308 },
  "bands": [
    { "kind": "border", "stitches": 124, "tile_width": 4, "repeats": 31,
      "chart": [[1, 0, 0, 0], [0, 1, 0, 1]], "added_stitches": [] },
    { "kind": "main", "stitches": 168, "tile_width": 12, "repeats": 14,
      "chart": [[0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1]], "added_stitches": [[0, 11], [3, 11]] }
  ],
  "increases": [ { "before": 92, "after": 124, "positions": [1, 4, 7] } ],
  "warnings": ["We added 7 contrast stitches to keep floats at 5 or less."]
}
```
- `chart` is one tile, row by row from the top: `1` = colours[0] (pattern), `0` = colours[1] (background). Repeat it `repeats` times across.
- `added_stitches` are `[row, col]` cells the engine changed to keep floats short. Draw them in a lighter shade.
- `bands` are in knitting order, from the neck down.
- `instructions` (the written pattern, as `[{ "section", "steps": [...] }]`) is added on Sunday morning.

## POST /designs: save a design for a share link
Body: the same request as `/design`. Response (201): `{ "id": "aB3xY9Qp" }`

## GET /designs/{id}: open a share link
Response (200): `{ "request": { ... }, "design": { ... same as /design ... } }`
Response (404): `{ "error": "no saved design with that link" }`

## POST /calc/{tool}: calculators

| tool | body | response |
|---|---|---|
| `gauge-from-swatch` | `{ "stitches": 20, "width_cm": 9, "rows": 28, "height_cm": 9.5 }` | `{ "sts_per_10cm": 22.2, "rows_per_10cm": 29.5 }` |
| `gauge-converter` | `{ "count": 100, "pattern_sts_per_10cm": 20, "your_sts_per_10cm": 22 }` | `{ "width_cm": 50.0, "your_count": 110, "even_count": 110 }` |
| `spread-evenly` | `{ "current": 100, "change": 12 }` (negative to decrease) | `{ "instructions": "(K9, M1) 4 times, then (K8, M1) 8 times", "result": 112 }` |

## Errors
Any bad input returns **400** with `{ "error": "message you can show the user as it is" }`.
The website shows that message. It never shows a generic "something went wrong" for a 400.
