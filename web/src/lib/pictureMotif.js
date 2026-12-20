// Turn an AI-drawn picture (an SVG icon from Nova) into a grid of stitches: find the dark shape, crop to it, and decide each
// stitch by how much of its little square is dark. The engine then checks the grid like any motif.

const SAMPLE = 256 // the picture is shrunk to this many pixels across before tracing
export const INK_SHARES = [0.45, 0.3, 0.6, 0.2, 0.75] // tried in turn: normal, bolder (thin drawings), lighter (heavy ones)

// The brightness that best splits dark shape from light background (Otsu's method).
export function otsuThreshold(lum) {
  const hist = new Array(256).fill(0)
  for (const v of lum) hist[Math.max(0, Math.min(255, Math.round(v)))]++
  const total = lum.length
  let sumAll = 0
  for (let i = 0; i < 256; i++) sumAll += i * hist[i]
  let sumBack = 0
  let weightBack = 0
  let best = 0
  let threshold = 128
  for (let t = 0; t < 256; t++) {
    weightBack += hist[t]
    if (!weightBack) continue
    const weightFore = total - weightBack
    if (!weightFore) break
    sumBack += t * hist[t]
    const between = weightBack * weightFore * (sumBack / weightBack - (sumAll - sumBack) / weightFore) ** 2
    if (between > best) {
      best = between
      threshold = t
    }
  }
  return threshold
}

// dark: 0/1 per pixel, size x size. Returns rows of # and . at most cols wide and maxRows tall.
export function traceMask(dark, size, cols, maxRows, inkShare = INK_SHARES[0]) {
  const rowCount = (y) => { let n = 0; for (let x = 0; x < size; x++) n += dark[y * size + x]; return n }
  const colCount = (x) => { let n = 0; for (let y = 0; y < size; y++) n += dark[y * size + x]; return n }
  const noise = size * 0.01
  const ys = [...Array(size).keys()].filter((y) => rowCount(y) > noise)
  const xs = [...Array(size).keys()].filter((x) => colCount(x) > noise)
  if (!ys.length || !xs.length) throw new Error('The AI picture came out empty. Try again.')
  const [x0, x1, y0, y1] = [xs[0], xs[xs.length - 1], ys[0], ys[ys.length - 1]]
  const bw = x1 - x0 + 1
  const bh = y1 - y0 + 1
  let c = cols
  let r = Math.max(1, Math.round((c * bh) / bw))
  if (r > maxRows) {
    r = maxRows
    c = Math.max(5, Math.round((r * bw) / bh))
  }
  const grid = []
  for (let gy = 0; gy < r; gy++) {
    const row = []
    for (let gx = 0; gx < c; gx++) {
      const sx0 = x0 + Math.floor((gx * bw) / c)
      const sx1 = x0 + Math.floor(((gx + 1) * bw) / c)
      const sy0 = y0 + Math.floor((gy * bh) / r)
      const sy1 = y0 + Math.floor(((gy + 1) * bh) / r)
      let ink = 0
      let all = 0
      for (let y = sy0; y < Math.max(sy1, sy0 + 1); y++) {
        for (let x = sx0; x < Math.max(sx1, sx0 + 1); x++) { ink += dark[y * size + x]; all++ }
      }
      row.push(ink / all >= inkShare ? 1 : 0)
    }
    grid.push(row)
  }
  return cleanUp(grid).map((row) => row.map((v) => (v ? '#' : '.')).join(''))
}

// Knitters hate lone stitches: drop single pattern stitches and fill single holes.
function cleanUp(grid) {
  const at = (y, x) => (grid[y]?.[x] ?? 0)
  return grid.map((row, y) => row.map((v, x) => {
    const around = at(y - 1, x) + at(y + 1, x) + at(y, x - 1) + at(y, x + 1)
    if (v && around === 0) return 0
    if (!v && around >= 3) return 1
    return v
  }))
}

// An SVG drawing as something an <img> can show. Shown as an image, an SVG can't run any code.
// Some browsers can't draw an SVG that doesn't say its size, so give it one.
export function svgDataUrl(svg) {
  const sized = /<svg\b[^>]*\bwidth=/i.test(svg) ? svg : svg.replace(/<svg\b/i, '<svg width="512" height="512"')
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(sized)}`
}

// Browser only: a picture (data URL) in, the dark/light mask out.
async function pictureMask(src) {
  const image = new Image()
  image.src = src
  await image.decode()
  const canvas = document.createElement('canvas')
  canvas.width = SAMPLE
  canvas.height = SAMPLE
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(0, 0, SAMPLE, SAMPLE)
  ctx.drawImage(image, 0, 0, SAMPLE, SAMPLE)
  const { data } = ctx.getImageData(0, 0, SAMPLE, SAMPLE)
  const lum = new Float32Array(SAMPLE * SAMPLE)
  for (let i = 0; i < lum.length; i++) lum[i] = 0.299 * data[i * 4] + 0.587 * data[i * 4 + 1] + 0.114 * data[i * 4 + 2]
  const threshold = otsuThreshold(lum)
  let dark = Uint8Array.from(lum, (v) => (v <= threshold ? 1 : 0)) // Otsu puts the threshold itself in the dark group
  const darkShare = dark.reduce((a, b) => a + b, 0) / dark.length
  if (darkShare > 0.6) dark = dark.map((v) => 1 - v) // a light shape on a dark background: flip it
  return dark
}

// Fill everything a flood from the picture's edge can't reach: an outline drawing (a ring shaped like a heart)
// becomes the solid shape it outlines.
export function fillHoles(dark, size) {
  const outside = new Uint8Array(dark.length)
  const stack = []
  for (let i = 0; i < size; i++) stack.push(i, (size - 1) * size + i, i * size, i * size + size - 1)
  while (stack.length) {
    const p = stack.pop()
    if (outside[p] || dark[p]) continue
    outside[p] = 1
    const x = p % size
    if (x > 0) stack.push(p - 1)
    if (x < size - 1) stack.push(p + 1)
    if (p >= size) stack.push(p - size)
    if (p < dark.length - size) stack.push(p + size)
  }
  return Uint8Array.from(outside, (v) => (v ? 0 : 1))
}

// Share of the drawing's own box that is ink: a thin outline is mostly empty inside.
export function inkShareInBox(dark, size) {
  let x0 = size, x1 = -1, y0 = size, y1 = -1, ink = 0
  for (let p = 0; p < dark.length; p++) {
    if (!dark[p]) continue
    const x = p % size, y = (p - x) / size
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); ink++
  }
  return x1 < 0 ? 0 : ink / ((x1 - x0 + 1) * (y1 - y0 + 1))
}

// Trace the picture, and let `accept` (the engine) say whether the stitches can be knitted.
// A thin drawing may need a bolder trace, a heavy one a lighter trace, so a few settings are tried.
export async function pictureToMotif(src, cols, maxRows, accept) {
  const drawn = await pictureMask(src)
  // A thin outline traces into a ring of stitches: try it filled in first. A solid drawing is left as it is.
  const masks = inkShareInBox(drawn, SAMPLE) < 0.35 ? [fillHoles(drawn, SAMPLE), drawn] : [drawn]
  let lastError = null
  for (const dark of masks) {
    for (const share of INK_SHARES) {
      try {
        const rows = traceMask(dark, SAMPLE, cols, maxRows, share)
        await accept(rows)
        return rows
      } catch (e) {
        lastError = e
      }
    }
  }
  throw lastError ?? new Error('The AI drawing could not be turned into stitches.')
}
