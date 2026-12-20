# Heather Season
**Live site:** [https://vanguard-heather-season.amplify.app/]  
**Demo video:** [https://youtu.be/xcayVc9EGIo]  
**Writeup:** [WRITEUP.md](WRITEUP.md)

Knittable winter sweaters, designed with AI and checked by a real knitting engine. Built for the WeMakeDevs × AWS hackathon by Team Vanguard.
Knittable winter sweater patterns, made for you. Pick a sweater style, choose a motif, a phrase or an AI-designed motif from a short quiz, and get a real round-yoke pattern with charts, stitch counts and step-by-step instructions you can knit tonight.

Built by team **Vanguard** for the WeMakeDevs AWS winter hackathon.

## Why it's different

Most "AI sweater" tools make a pretty picture you can't knit. Here the picture is drawn *from* the pattern:

- **The engine does the maths.** It sizes the sweater from your chest and gauge, fits the motif so it repeats evenly around the yoke, spaces the increases, and writes the instructions.
- **Floats stay safe.** A float is the strand of yarn carried behind the work. Long floats snag fingers. The engine never changes your design to fix this. Instead it marks a **catch stitch** on the chart wherever the carried yarn must be trapped, using a limit set by your skill level (3 stitches for beginners and kids' sweaters, 5 for intermediate, 7 for expert).
- **The AI is checked.** The AI motif comes back as a small grid. The engine tidies it, mirrors it so it's symmetric and checks it can be knitted before it ever reaches you.

## Features

- **Two garments.** A round-yoke pullover (colourwork knitted in, top down) and a drop-shoulder pullover (4 flat pieces, design stitched on anywhere: chest, centre, back, sleeve, hem or scattered)
- **Two quizzes.** A blind-box personality quiz that picks everything and explains why, and a step-by-step customise flow
- **Real sizes.** Craft Yarn Council standard body measurements, women XS to 5XL, men S to 5XL, kids 0–4 months to 16–17 years, or your own measurements
- **Necklines that really work:** crew, scoop, V, square, boat, mock and turtle on the flat sweater, with every neck opening checked against the wearer's head size (small kids get shoulder buttons when needed)
- 9 round-yoke base styles: 3 women (cropped balloon, ruffle trim, relaxed roll neck), 3 men (classic crew, folded turtleneck, rugged rolled edge), 3 kids (classic, rolled edge, mini turtle)
- Beginner, intermediate and expert levels that limit motifs, bands, sizes and float length
- Motif library, phrases (up to 24 characters, e.g. `I ♥ MY DOG`), and AI motifs from a 6-question quiz
- Knitted-look preview where every V in the yoke is a real stitch from your chart
- AI photo of your sweater for inspiration (the chart stays the source of truth)
- Charts with stitch and round numbers, repeat lines and catch marks
- Printable pattern with tick boxes
- Calculators: gauge from a swatch, gauge converter, increase or decrease evenly
- Share links

## Built on AWS

```
Browser (React, hosted on AWS Amplify)
   │  HTTPS
   ▼
Amazon API Gateway (HTTP API, CORS, throttling)
   ├── DesignFunction (Lambda, Python 3.12)  ─ engine, options, calculators
   │        └── Amazon DynamoDB  ─ saved designs for share links
   ├── AIMotifFunction (Lambda)  ─ Amazon Bedrock: Amazon Nova 2 Lite
   └── PhotoFunction (Lambda)    ─ Amazon Bedrock: Stability Stable Image Control Structure
```

Everything is defined in `backend/template.yaml` (AWS SAM). Why these pieces:

- **Lambda**: a pattern takes milliseconds to compute and traffic is bursty, so we pay only per request and never run an idle server.
- **API Gateway HTTP API**: one cheap entry point with CORS and rate limits, so nobody can run up the Bedrock bill.
- **DynamoDB on-demand**: share links are simple key lookups; no capacity to manage.
- **Bedrock**: Nova 2 Lite designs motifs as text grids the engine can check; Stability Control Structure turns our preview into a photo while keeping its shape.
- **Amplify Hosting**: builds the website from GitHub on every push.

## Repo layout

```
backend/   Lambda code and the knitting engine (backend/engine/), SAM template
tests/     591 pytest tests
docs/      API contract and example request/response
tools/     local_api.py: run the API on your laptop with fake AWS, for website work
web/       the React website (Amplify builds it using amplify.yml)
```

## Run it locally

Backend checks (Python 3.12):

```
pip install pytest ruff mypy boto3
pytest -q
ruff check .
```

Website with no AWS (fake AI and storage):

```
python tools/local_api.py          # terminal 1
cd web
echo VITE_API_URL=http://127.0.0.1:8787 > .env.local
npm install
npm run dev                        # terminal 2, open the link it prints
```

## Deploy

```
cd backend
sam build
sam deploy --guided     # stack name heather-season, region ap-south-1
```

Bedrock models run in us-east-1 (Amazon Nova 2 Lite and Stability Stable Image Control Structure; models are enabled automatically on first use). Amplify builds the site from `amplify.jsonc` in the repo root: connect this repo in Amplify and add the environment variable `VITE_API_URL` (not secret) with the `ApiUrl` output from `sam deploy`.

## Honest limits

- Body sizes come from the Craft Yarn Council charts. Garment length, drop-shoulder ease and neck proportions are our defaults.
- Percentages for neck, sleeves and yoke depth follow common top-down yoke practice. Please knit a swatch and try the sweater on as you go.
- The AI photo is for inspiration only. Your exact pattern is the chart.

## Team Vanguard

- Harsitha Senthilkumar: lead, backend and engine
- Shanjana priya: design, content and demo video
- Varshni Kannan: website
