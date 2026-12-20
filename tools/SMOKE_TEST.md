# Smoke test

Calls every Heather Season API route once and prints PASS or FAIL for each, with the time it took.

## Setup (once)
From the repo root (`vanguard-heather-season`):
```
.\.venv\Scripts\python -m pip install requests boto3
```

## 1. On your laptop (free)
Terminal 1:
```
.\.venv\Scripts\python tools\local_api.py
```
Terminal 2:
```
.\.venv\Scripts\python tools\smoke_test.py http://127.0.0.1:8787 --ai
```
All 14 should pass. Locally the AI is fake: the motif picture is always a heart, and the photo is the picture sent back.

## 2. On the live API
Without AI (free, 10 checks):
```
.\.venv\Scripts\python tools\smoke_test.py https://833dgyphr7.execute-api.ap-south-1.amazonaws.com
```
With AI (14 checks, costs a few rupees for the pictures and photos):
```
.\.venv\Scripts\python tools\smoke_test.py https://833dgyphr7.execute-api.ap-south-1.amazonaws.com --ai
```
It saves `smoke_motif.png`, `smoke_photo_yoke.jpg` and `smoke_photo_drop.jpg` in the folder you ran it from,
so you can look at what the AI made. Don't commit those files.

## What it checks
1. GET /options: 9 styles, 14+ motifs, kids sizes from 0-4m, 7 necklines
2. POST /design: a round yoke with 8 pattern sections
3. POST /design with chest 5 cm: refused with a 400 and a message
4. POST /designs: saves a design
5. GET /designs/{id}: the share link opens the same design
6. GET /designs/nope123: 404
7. POST /calc/spread-evenly: 100 + 12 = 112
8. POST /design: a newborn drop-shoulder sweater, with shoulder buttons
9. GET /quiz: 7 + 7 questions
10. POST /quiz: a personality, an AI subject, and a design the engine accepts
11. POST /motif-picture (--ai): a PNG drawn by Stability Stable Image Core
12. POST /ai-motif (--ai): Nova draws an 11-wide motif
13. POST /photo (--ai): round-yoke photo
14. POST /photo (--ai): drop-shoulder photo with motif and placement

Exit code: 0 if everything passed, 1 if anything failed.
