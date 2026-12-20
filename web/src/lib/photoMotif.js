// Take the motif out of the AI photo, so the chart is the motif the photo shows.
// Every pixel is sorted into background, main colour or pattern colour (k-means, starting from the
// border's colour and the two yarn colours, so the photo's lighting doesn't fool it). The biggest
// pattern-coloured shape that doesn't touch the edge is the motif; small parts right next to it
// (eyes, snowflake arms) come along. The mask then goes through the same tracer as AI drawings.
import { INK_SHARES, traceMask } from './pictureMotif.js'

const WORK = 800 // the photo is shrunk to this many pixels across before looking for the motif (small motifs need detail)

export const hexRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))

function borderColour(data, w, h) {
  const sums = [0, 0, 0]
  let n = 0
  const add = (x, y) => { const i = (y * w + x) * 4; sums[0] += data[i]; sums[1] += data[i + 1]; sums[2] += data[i + 2]; n++ }
  for (let x = 0; x < w; x++) { add(x, 0); add(x, h - 1) }
  for (let y = 0; y < h; y++) { add(0, y); add(w - 1, y) }
  return sums.map((s) => s / n)
}

// 0 background, 1 main colour, 2 pattern colour, per pixel.
export function classify(data, w, h, patternHex, mainHex) {
  const centres = [borderColour(data, w, h), hexRgb(mainHex), hexRgb(patternHex)]
  const labels = new Uint8Array(w * h)
  for (let round = 0; round < 6; round++) {
    const sums = centres.map(() => [0, 0, 0, 0])
    for (let p = 0; p < labels.length; p++) {
      const i = p * 4
      let best = 0
      let bestD = Infinity
      for (let k = 0; k < 3; k++) {
        const c = centres[k]
        const d = (data[i] - c[0]) ** 2 + (data[i + 1] - c[1]) ** 2 + (data[i + 2] - c[2]) ** 2
        if (d < bestD) { bestD = d; best = k }
      }
      labels[p] = best
      const s = sums[best]
      s[0] += data[i]; s[1] += data[i + 1]; s[2] += data[i + 2]; s[3]++
    }
    sums.forEach((s, k) => { if (s[3]) centres[k] = [s[0] / s[3], s[1] / s[3], s[2] / s[3]] })
  }
  return labels
}

function components(labels, w, h) {
  const seen = new Int32Array(w * h).fill(-1)
  const parts = []
  for (let start = 0; start < labels.length; start++) {
    if (labels[start] !== 2 || seen[start] >= 0) continue
    const id = parts.length
    const part = { pixels: [], x0: w, x1: 0, y0: h, y1: 0, edge: false }
    const stack = [start]
    seen[start] = id
    while (stack.length) {
      const p = stack.pop()
      const x = p % w
      const y = (p - x) / w
      part.pixels.push(p)
      part.x0 = Math.min(part.x0, x); part.x1 = Math.max(part.x1, x)
      part.y0 = Math.min(part.y0, y); part.y1 = Math.max(part.y1, y)
      if (x === 0 || y === 0 || x === w - 1 || y === h - 1) part.edge = true
      for (const q of [x > 0 ? p - 1 : -1, x < w - 1 ? p + 1 : -1, y > 0 ? p - w : -1, y < h - 1 ? p + w : -1]) {
        if (q >= 0 && labels[q] === 2 && seen[q] < 0) { seen[q] = id; stack.push(q) }
      }
    }
    parts.push(part)
  }
  return parts
}

// The motif as a square 0/1 mask for traceMask, plus where it sits in the photo (pixels of the shrunk photo).
export function motifMask(data, w, h, patternHex, mainHex) {
  const parts = components(classify(data, w, h, patternHex, mainHex), w, h)
    .filter((p) => !p.edge && p.pixels.length >= w * h * 0.0008)
    .sort((a, b) => b.pixels.length - a.pixels.length)
  if (!parts.length) throw new Error('No motif could be found in the AI photo.')
  const main = parts[0]
  const margin = 0.15 * Math.max(main.x1 - main.x0, main.y1 - main.y0)
  const near = (p) => {
    const cx = (p.x0 + p.x1) / 2
    const cy = (p.y0 + p.y1) / 2
    return cx >= main.x0 - margin && cx <= main.x1 + margin && cy >= main.y0 - margin && cy <= main.y1 + margin
  }
  const kept = parts.filter((p) => p === main || (p.pixels.length >= main.pixels.length * 0.08 && near(p)))
  const box = {
    x0: Math.min(...kept.map((p) => p.x0)), x1: Math.max(...kept.map((p) => p.x1)),
    y0: Math.min(...kept.map((p) => p.y0)), y1: Math.max(...kept.map((p) => p.y1)),
  }
  const size = Math.max(box.x1 - box.x0, box.y1 - box.y0) + 5
  const mask = new Uint8Array(size * size)
  for (const part of kept) {
    for (const p of part.pixels) {
      const x = (p % w) - box.x0 + 2
      const y = Math.floor(p / w) - box.y0 + 2
      mask[y * size + x] = 1
    }
  }
  return { mask, size, box }
}

// Browser only. Returns the stitches and a close-up of the motif in the photo, once `accept` (the engine)
// says the stitches can be knitted.
export async function photoToMotif(photoSrc, colours, cols, maxRows, accept) {
  const image = new Image()
  image.src = photoSrc
  await image.decode()
  const w = WORK
  const h = Math.round((WORK * image.naturalHeight) / image.naturalWidth)
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  ctx.drawImage(image, 0, 0, w, h)
  const { mask, size, box } = motifMask(ctx.getImageData(0, 0, w, h).data, w, h, colours[0], colours[1])
  let lastError = null
  for (const share of INK_SHARES) {
    try {
      const rows = traceMask(mask, size, cols, maxRows, share)
      await accept(rows)
      return { rows, closeUp: closeUp(image, box, w) }
    } catch (e) {
      lastError = e
    }
  }
  throw lastError ?? new Error('The motif in the AI photo could not be turned into stitches.')
}

function closeUp(image, box, w) {
  const scale = image.naturalWidth / w
  const pad = 0.15 * Math.max(box.x1 - box.x0, box.y1 - box.y0)
  const x = Math.max(0, (box.x0 - pad) * scale)
  const y = Math.max(0, (box.y0 - pad) * scale)
  const cw = Math.min(image.naturalWidth - x, (box.x1 - box.x0 + 2 * pad) * scale)
  const ch = Math.min(image.naturalHeight - y, (box.y1 - box.y0 + 2 * pad) * scale)
  const canvas = document.createElement('canvas')
  canvas.width = 300
  canvas.height = Math.round((300 * ch) / cw)
  canvas.getContext('2d').drawImage(image, x, y, cw, ch, 0, 0, canvas.width, canvas.height)
  return canvas.toDataURL('image/jpeg', 0.9)
}
