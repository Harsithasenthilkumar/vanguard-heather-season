# Heather Season website

React 19 + Vite. Talks to the Heather Season API (see `../docs/contract.md`).

```
npm install
cp .env.example .env.local     # then put the API address in VITE_API_URL
npm run dev                    # local site
npm test                       # logic tests (node --test)
npm run build                  # production build in dist/
```

No AWS yet? Run `python tools/local_api.py` from the repo root and use `VITE_API_URL=http://127.0.0.1:8787`.

## Where things are

- `src/App.jsx`: pages, the current design, calls to the API
- `src/api.js`: every API call in one place
- `src/lib/`: plain logic with no React: `request.js` (rules), `garment.js` (both garments), `surprise.js` (quiz),
  `preview.js` (round-yoke drawing), `dropPreview.js` (drop-shoulder drawing), `chart.js`, `contrast.js`
- `src/components/`: one file per page or card. Pages: `HomePage`, `SurprisePage` (blind box), `CustomisePage`
  (step by step), `StudioPage`, `PatternPage`, `ToolsPage`. Pictures for necklines, garments and measurements: `Icons.jsx`
- `public/styles/`: the 9 round-yoke style pictures
