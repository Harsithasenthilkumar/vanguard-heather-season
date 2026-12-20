# Heather Season API contract

This is the agreement between the website and the backend. Don't change it without telling the Lead.
Base URL: the `ApiUrl` from `sam deploy`. The website reads it from `VITE_API_URL`.

## GET /options: what the website may offer
Response: `{ "styles": [{ "key", "label", "group", "default_ease_cm", "cropped", "neck", "hem", "cuff", "sleeve" }],
"levels": { "beginner": { "float_limit", "bands", "scales", "motifs", "custom", "text" }, ... }, "motifs": ["snowflake", ...] }`.
Load it once when the site opens, and build the pickers from it, so the website never disagrees with the engine.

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
  "level": "intermediate",
  "style": "men-crew"
}
```

| Field | Allowed values |
|---|---|
| `chest_cm` | number, 45 to 160 (kids sizes need the low end) |
| `ease_cm` | number, 0 to 30 (snug +4, relaxed +8, oversized +15) |
| `gauge.sts` | stitches per 10 cm, 10 to 40 |
| `gauge.rows` | rows per 10 cm, 10 to 50 |
| `colours` | exactly 2 different hex colours, `"#RRGGBB"` |
| `motif` | one of three shapes, below |
| `bands` | `1` or `3` |
| `scale` | `"S"`, `"M"` or `"L"` |
| `level` | `"beginner"`, `"intermediate"` or `"expert"` |
| `style` | one of the 9 keys below, e.g. `"men-crew"` |

`motif` is one of:
- a library name: `"snowflake"`, `"pine"`, `"reindeer"`, `"hearts"`, `"diamonds"`, `"note"`, `"clef"`, `"paw"`, `"bone"`, `"dog"`
- a drawn or picture motif: `{ "custom": ["..#..", ".###.", "#####"] }` (`#` pattern, `.` background, at most 24x24)
- a phrase: `{ "text": "I ♥ MY DOG" }` (at most 24 characters: letters, numbers, spaces and `! ' . , - ? ♥`)
- an AI-designed motif: `{ "ai": ["...", ...] }`, the `rows` returned by `POST /ai-motif` (allowed at every level)

### The 9 base styles
`style` is one of these keys. Every style is a round-yoke pullover knitted top down; only the neck, edges,
sleeves and length change. Kids styles never allow a float longer than 3 stitches, so small fingers don't catch.

| key | Shown as | Neck | Hem | Cuffs | Sleeves | Starting ease |
|---|---|---|---|---|---|---|
| `women-balloon` | Women: Cropped balloon | mock neck 6 cm | rib 4 cm, cropped | rib 5 cm | balloon | +15 cm |
| `women-ruffle` | Women: Ruffle trim | rib 2.5 cm | frill | frill | tapered | +8 cm |
| `women-rollneck` | Women: Relaxed roll neck | rolled 5 cm | rolled 3 cm | rib 5 cm | tapered | +12 cm |
| `men-crew` | Men: Classic crew | rib 2.5 cm | rib 5 cm | rib 5 cm | tapered | +10 cm |
| `men-turtle` | Men: Folded turtleneck | rib 18 cm, folds | rib 6 cm | rib 6 cm | tapered | +10 cm |
| `men-rugged` | Men: Rugged rolled edge | rolled 5 cm | rolled 4 cm | rolled 4 cm | tapered | +12 cm |
| `kids-classic` | Kids: Classic | rib 2 cm | rib 3 cm | rib 3 cm | tapered | +8 cm |
| `kids-rolled` | Kids: Rolled edges | rolled 3 cm | rolled 3 cm | rolled 3 cm | tapered | +10 cm |
| `kids-mini-turtle` | Kids: Mini turtleneck | mock neck 6 cm | rib 3 cm | rib 3 cm | tapered | +8 cm |

Kids sizes (website): age 2, 4, 6, 8, 10 = chest 53, 58.5, 63.5, 67, 71 cm (Craft Yarn Council).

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
      "chart": [[1, 0, 0, 0], [0, 1, 0, 1]], "catch_stitches": [] },
    { "kind": "main", "stitches": 168, "tile_width": 12, "repeats": 14,
      "chart": [[0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1]], "catch_stitches": [[4, 3]] }
  ],
  "increases": [ { "before": 92, "after": 124, "positions": [1, 4, 7] } ],
  "instructions": [ { "section": "Neck", "steps": ["With the smaller needle and colour B, cast on 92 stitches."] } ],
  "warnings": ["We added 7 contrast stitches to keep floats at 5 or less."]
}
```
- `chart` is one tile, row by row from the top: `1` = colours[0] (pattern), `0` = colours[1] (background). Repeat it `repeats` times across.
- `chart` is exactly the design; the engine never changes stitches.
- `catch_stitches` are `[row, col]` cells where the knitter catches (traps) the carried yarn behind the stitch,
  so no float is longer than the level allows. Mark them on the chart with a small dot. The preview doesn't show
  them, because catches are hidden on the inside of the sweater.
- `bands` are in knitting order, from the neck down.
- `instructions` is the written pattern: `[{ "section": "Neck", "steps": ["Cast on 92 stitches...", ...] }, ...]`,
  always 8 sections in this order: Materials, Gauge, Neck, Yoke, Divide for body and sleeves, Body,
  Sleeves (make 2), Finishing. Show each section as a heading with numbered steps.

- `main_motif` is the main band's motif before scaling, as rows of `#` and `.` (show it as "your motif").

## POST /ai-motif: an AI designs a motif from the quiz (for people who can't decide)
Made by Amazon Nova 2 Lite on Bedrock. The engine mirrors it left to right and checks it's balanced; then use it in
`/design` like any motif, where fit, gauge and float catches are checked as usual.
Body: `{ "answers": { "evening": "cosy at home", "love": "dogs", "feel": "calm" }, "level": "beginner", "style": "kids-classic" }`
(1 to 10 answers, each 40 characters or less). Response (200):
`{ "name": "Puppy Hearts", "why": "One sentence linking it to their answers.", "rows": ["..##...##..", ...] }`.
Takes a few seconds: show a spinner. Show the name and the "why" line. A "Generate again" button gives a new one.

## POST /designs: save a design for a share link
Body: the same request as `/design`. Response (201): `{ "id": "aB3xY9Qp" }`

## GET /designs/{id}: open a share link
Response (200): `{ "request": { ... }, "design": { ... same as /design ... } }`
Response (404): `{ "error": "no saved design with that link" }`

## POST /photo: AI photo of the design (optional, about $0.07 per photo)
Made by Stability AI's Control Structure model on Amazon Bedrock. It follows the layout of the preview you send,
so the photo keeps the real sweater shape and yoke bands. Only call it when the person presses the button.
Body: `{ "style": "women-ruffle", "colours": ["#B03A6B", "#F7EDEB"], "image": "<the preview canvas as base64 JPEG or PNG>" }`
(`canvas.toDataURL("image/jpeg", 0.9)` is fine; the `data:` prefix is allowed). Response (200): `{ "image": "<base64 jpeg>" }`.
Takes about 5 to 20 seconds: show a spinner. Label it in the UI: "AI photo for inspiration. Your exact pattern is the chart."

## POST /calc/{tool}: calculators

| tool | body | response |
|---|---|---|
| `gauge-from-swatch` | `{ "stitches": 20, "width_cm": 9, "rows": 28, "height_cm": 9.5 }` | `{ "sts_per_10cm": 22.2, "rows_per_10cm": 29.5 }` |
| `gauge-converter` | `{ "count": 100, "pattern_sts_per_10cm": 20, "your_sts_per_10cm": 22 }` | `{ "width_cm": 50.0, "your_count": 110, "even_count": 110 }` |
| `spread-evenly` | `{ "current": 100, "change": 12 }` (negative to decrease) | `{ "instructions": "(K9, M1) 4 times, then (K8, M1) 8 times", "result": 112 }` |

## Errors
Any bad input returns **400** with `{ "error": "message you can show the user as it is" }`.
The website shows that message. It never shows a generic "something went wrong" for a 400.

---

# Added 20 Dec: two garments, sizes and the blind-box quiz

## GET /options: new fields
- `garments`: `{ "yoke": "...", "drop": "..." }` with a one-line description of each.
- `yoke_necks`: `["rib", "mock", "turtle", "rolled"]`: necklines a round yoke can swap to (`rib` is the crew neck).
- `necklines`: drop-shoulder necklines, `{ "crew": { "label": "Crew neck", "groups": ["women", "men", "kids"] }, ... }`.
  Only show a neckline to the groups listed.
- `placements`: `{ "chest": "Small motif on the left chest", ... }` (chest, centre, back, sleeve, hem, scattered).
- `sizes`: `{ "women": [{ "key": "M", "label": "M", "chest_cm": 94 }], "men": [...], "kids": [{ "key": "0-4m", "label": "0–4 months", ... }] }`.
  Craft Yarn Council standard body sizes. No XXS (and no men's XS): CYC has none, so those people use custom measurements.
- `custom_measurements`: `{ "length_cm": { "min": 25, "max": 90 }, ... }`: what the drop-shoulder garment can use.
- `yoke_min_chest_cm`: 45. Smaller sizes (0–4 and 4–6 months) only get the drop-shoulder garment.

## POST /design: `garment` field
Every request may carry `"garment": "yoke"` (the default, as above) or `"garment": "drop"`. Every response has `garment`.

Round yoke only: optional `"neck": "rib" | "mock" | "turtle" | "rolled"` swaps the style's neckline.

### Drop-shoulder request
```json
{
  "garment": "drop",
  "group": "women",
  "size": "M",
  "measurements": { "length_cm": 62 },
  "ease_cm": 15,
  "gauge": { "sts": 22, "rows": 30 },
  "colours": ["#222c48", "#f0dcc3"],
  "motif": "snowflake",
  "scale": "M",
  "level": "beginner",
  "neckline": "v",
  "placement": "centre"
}
```
- `group`: women, men or kids. `size`: a key from `/options` sizes, or leave it out and send `chest_cm` (38–165);
  the other measurements then come from the nearest chart size.
- `measurements` (all optional, cm): `length_cm`, `cross_back_cm`, `upper_arm_cm`, `armhole_cm`, `arm_length_cm`
  (shoulder point to wrist), `wrist_cm`. Waist, hip and height don't change this sweater, so they aren't asked.
- `ease_cm` 0–40 (suggest 15 for adults, 8 for kids). `motif` as for the yoke; any level may use a phrase here.
- `neckline`: crew, scoop, v, square, boat, mock, turtle (check `groups`). `placement`: see `/options`.

### Drop-shoulder response
`{ "garment": "drop", "counts": { "cast_on", "hem_rows", "length_rows", "armhole_marker_row", "shoulder", "neck": {...},
"sleeve_cast_on", "sleeve_top", "sleeve_rows", "cuff_rows", "sleeve_increase_every", "sleeve_increases" },
"finished_cm": { "chest", "length", "armhole_depth", "sleeve_top", "cuff", "sleeve_length", "neck_width", "front_neck_depth" },
"motif_chart": [[0,1,...]], "places": [{ "piece": "front" | "back" | "sleeve", "row", "stitch" }],
"duplicate_stitches", "instructions": [...], "warnings": [...], "main_motif": [...] }`

- `places`: where each copy of `motif_chart` goes. `row` = piece row of the chart's bottom row, counted from the cast-on.
  `stitch` = the chart's right-hand column, counted from the right edge with the right side facing.
  A `sleeve` place means both sleeves.
- `counts.neck.shoulder_opening`: true when the neck opening is too small to pass over the head (small children's
  crew-type necks). The pattern then adds 2 buttons on the left shoulder. Show it on the preview if you can.

## GET /quiz: blind-box questions
`{ "sets": { "women": [{ "id": "q3", "title": "The Nails Check: {their} nails are usually…", "options": [4 labels] }, ...7],
"men": [...] }, "pronouns": { "me": { "they": "you", "their": "your", "them": "you", "Their": "Your" }, "women": {...},
"men": {...}, "unisex": {...} }, "skill": { "title", "options": { "beginner": "Just starting out", ... } },
"obsessions": { "sports": { "sport": [...], "number": "text" }, "pet": {...}, "music": {...}, ... },
"sizes": { "women": ["XS", ...], "men": ["S", ...] }, "builds": ["slim", "athletic", "broad"] }`

Fill `{they}`, `{their}`, `{them}`, `{Their}` from `pronouns`: `me` when it's for themselves, otherwise the fit.

## POST /quiz: blind-box result
```json
{
  "for": "friend",
  "fit": "unisex",
  "set": "women",
  "skill": "beginner",
  "answers": { "q3": 0, "q4": 2, "q5": 1, "q6": 3, "q7": 0, "q8": 1, "q9": 2 },
  "obsessions": { "pet": { "kind": "dog", "breed": "", "colour": "", "name": "Bruno" } },
  "note": "",
  "size": "M",
  "build": "athletic",
  "seed": 1
}
```
- `answers`: index (0–3) of the chosen option for each question in the set. `set` only for `unisex`.
- `obsessions`: only the ones picked; every follow-up is optional. `note`: up to 160 characters.
- `seed`: any whole number. "Show me another" = the same answers with a new seed.

Response: `{ "request": { a full /design request, either garment }, "ai_answers": { ... } | null,
"fallback_motif": "snowflake", "personality": { "name": "Dreamy Homebody", "blend": [{ "trait", "label", "percent" } x2],
"palette": [{ "hex", "meaning" } x2], "why": ["...", ...], "quote": "..." }, "seed": 1 }`

- `request` is already checked by the engine: send it straight to `POST /design`.
- If `ai_answers` is not null, the hero is an AI doodle: call `POST /ai-motif` with `{ "answers": ai_answers,
  "level": request.level, "style": request.style or "drop" }`, then replace `request.motif` with `{ "ai": rows }`.
  If the AI fails, keep `request` as it is (it already has the fallback motif).

---

# Added 20 Dec (afternoon): AI motif pictures and a bigger motif library

## POST /motif-picture: the AI draws a motif picture
Request: `{ "subject": "a sleeping fox" }`. `subject`: 2–60 characters (letters, numbers, spaces, `' - , . &`).
Response: `{ "svg": "<svg ...>...</svg>" }`: a bold flat icon in one dark colour on white, drawn as SVG code by
Amazon Nova 2 Lite (us-east-1). (Every text-to-image model on Bedrock is Legacy or in preview, so Nova draws it.)
SVGs with scripts, event handlers, links, images or styles are refused. Show it only as an `<img>`.
The website draws it on a canvas, traces it into rows of `#` and `.` and sends them to `/design` as
`"motif": { "picture": [rows] }`.

## New motif kind: `{ "picture": [rows] }`
Rows traced from an AI picture: up to 24 x 24, all the same length. Allowed at every level. The engine trims blank
edges and refuses a tracing that is too small, too faint or too solid (400 with a message).

## POST /quiz: new response fields
- `picture_subject`: what the AI should draw for this person, or `null` when the motif is words (a jersey number or
  "BRUNO'S MOM"). Call `/motif-picture` with it, trace it, and use it as the motif; fall back to `ai_answers`, then
  to the request's own motif.
- `personality.motif_line`: the index of the "why" line that talks about the motif, so it can be reworded when the
  AI picture is used.

## POST /photo: optional extra fields
`"motif"` (up to 60 characters, e.g. `"snowflake"` or `the words "ON REPEAT"`) and `"placement"` (drop shoulder).
The prompt now names the colours (e.g. "navy blue") instead of hex codes, so photos match the design better.

## Motif library
cat, diamonds, dog, hearts, mitten, moon, mountains, note, paw, pine, reindeer, snowflake, snowman, star
(plus the border). Beginners get: hearts, diamonds, pine, paw, star, snowman, mitten.
