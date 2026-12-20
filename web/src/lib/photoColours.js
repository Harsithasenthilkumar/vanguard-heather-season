// The image model follows the sketch's shape but sometimes mixes up the two yarn colours (a pink body
// with green birds comes back green with pink birds). So repaint the photo in the design's exact colours:
// find the sweater (everything a "magic wand" from the photo's edges can't reach across the smooth studio
// background), sort its pixels into the two yarns, call the bigger part the body, and give each part its
// yarn colour while keeping the light and shade of the knit.
import { hexRgb } from './photoMotif.js'

const MASK = 200 // the sweater's outline is worked out on a copy of the photo this many pixels across
const SMOOTH = 14 // neighbouring background pixels differ by less than this (sum of R, G, B differences)

const lum = (r, g, b) => 0.299 * r + 0.587 * g + 0.114 * b

function shrink(data, w, h, mw, mh) {
  const out = new Float32Array(mw * mh * 3)
  for (let y = 0; y < mh; y++) {
    const y0 = Math.floor((y * h) / mh)
    const y1 = Math.max(Math.floor(((y + 1) * h) / mh), y0 + 1)
    for (let x = 0; x < mw; x++) {
      const x0 = Math.floor((x * w) / mw)
      const x1 = Math.max(Math.floor(((x + 1) * w) / mw), x0 + 1)
      let n = 0
      const sum = [0, 0, 0]
      for (let yy = y0; yy < y1; yy++) {
        for (let xx = x0; xx < x1; xx++) {
          const i = (yy * w + xx) * 4
          sum[0] += data[i]; sum[1] += data[i + 1]; sum[2] += data[i + 2]; n++
        }
      }
      for (let c = 0; c < 3; c++) out[(y * mw + x) * 3 + c] = sum[c] / n
    }
  }
  return out
}

const neighbours = (p, mw, size) => {
  const x = p % mw
  return [x > 0 ? p - 1 : -1, x < mw - 1 ? p + 1 : -1, p - mw, p + mw].filter((q) => q >= 0 && q < size)
}

// The sweater as 1s on a small copy of the photo, or null if it can't be found.
export function sweaterMask(data, w, h) {
  const mw = MASK
  const mh = Math.max(2, Math.round((MASK * h) / w))
  const size = mw * mh
  const px = shrink(data, w, h, mw, mh)
  const differ = (a, b) =>
    Math.abs(px[a * 3] - px[b * 3]) + Math.abs(px[a * 3 + 1] - px[b * 3 + 1]) + Math.abs(px[a * 3 + 2] - px[b * 3 + 2])
  const background = new Uint8Array(size)
  const stack = []
  for (let x = 0; x < mw; x++) stack.push(x, (mh - 1) * mw + x)
  for (let y = 0; y < mh; y++) stack.push(y * mw, y * mw + mw - 1)
  for (const p of stack) background[p] = 1
  while (stack.length) {
    const p = stack.pop()
    for (const q of neighbours(p, mw, size)) {
      if (!background[q] && differ(p, q) < SMOOTH) { background[q] = 1; stack.push(q) }
    }
  }
  // Keep the biggest piece that isn't background: the sweater. Stray specks in the background are dropped.
  const piece = new Int32Array(size).fill(-1)
  const sizes = []
  for (let start = 0; start < size; start++) {
    if (background[start] || piece[start] >= 0) continue
    const id = sizes.length
    let n = 0
    const todo = [start]
    piece[start] = id
    while (todo.length) {
      const p = todo.pop()
      n++
      for (const q of neighbours(p, mw, size)) if (!background[q] && piece[q] < 0) { piece[q] = id; todo.push(q) }
    }
    sizes.push(n)
  }
  if (!sizes.length) return null
  const biggest = sizes.indexOf(Math.max(...sizes))
  const back = [0, 0, 0]
  let backCount = 0
  for (let p = 0; p < size; p++) {
    if (!background[p]) continue
    for (let c = 0; c < 3; c++) back[c] += px[p * 3 + c]
    backCount++
  }
  return {
    mask: Uint8Array.from(piece, (id) => (id === biggest ? 1 : 0)), mw, mh, share: sizes[biggest] / size,
    background: back.map((v) => v / Math.max(1, backCount)),
  }
}

// data: RGBA pixels, changed in place. colours: [pattern, main] as hex. Returns false when it left the photo alone.
export function recolourPixels(data, w, h, colours) {
  const shape = sweaterMask(data, w, h)
  if (!shape || shape.share < 0.1 || shape.share > 0.9) return false // no clear sweater: leave the photo alone
  // Well inside the outline (EDGE cells from it) a pixel can only be yarn; near the edge it may be background or shadow.
  const { mask, mw, mh } = shape
  const EDGE = 3
  const core = Uint8Array.from(mask, (v, q) => {
    if (!v) return 0
    const qx = q % mw
    const qy = (q - qx) / mw
    for (let dy = -EDGE; dy <= EDGE; dy++) {
      for (let dx = -EDGE; dx <= EDGE; dx++) if (!mask[(qy + dy) * mw + qx + dx]) return 0
    }
    return 1
  })
  const labels = new Int8Array(w * h).fill(-1)
  const deep = new Uint8Array(w * h)
  for (let p = 0; p < labels.length; p++) {
    const x = p % w
    const y = (p - x) / w
    const q = Math.floor((y * mh) / h) * mw + Math.floor((x * mw) / w)
    if (mask[q]) labels[p] = 0
    deep[p] = core[q]
  }
  // Sort the sweater's pixels into the two yarns (k-means, starting from the two yarn colours). The edge of the
  // outline is rough and the sweater casts a shadow, so background and shadow get groups too (2 and 3),
  // and those pixels are left as they are.
  const centres = [hexRgb(colours[0]), hexRgb(colours[1]), shape.background, shape.background.map((v) => v * 0.6)]
  for (let round = 0; round < 6; round++) {
    const sums = centres.map(() => [0, 0, 0, 0])
    for (let p = 0; p < labels.length; p++) {
      if (labels[p] < 0) continue
      const i = p * 4
      const d = centres.map((c) => (data[i] - c[0]) ** 2 + (data[i + 1] - c[1]) ** 2 + (data[i + 2] - c[2]) ** 2)
      const k = deep[p] ? (d[0] <= d[1] ? 0 : 1) : d.indexOf(Math.min(...d))
      labels[p] = k
      sums[k][0] += data[i]; sums[k][1] += data[i + 1]; sums[k][2] += data[i + 2]; sums[k][3]++
    }
    sums.forEach((s, k) => { if (s[3]) centres[k] = [s[0] / s[3], s[1] / s[3], s[2] / s[3]] })
  }
  const count = [0, 0]
  const light = [0, 0]
  for (let p = 0; p < labels.length; p++) {
    if (labels[p] < 0 || labels[p] > 1) continue
    count[labels[p]]++
    light[labels[p]] += lum(data[p * 4], data[p * 4 + 1], data[p * 4 + 2])
  }
  if (!count[0] || !count[1]) return false
  // The bigger yarn part is the body, whatever colour the model gave it.
  const [pattern, main] = [hexRgb(colours[0]), hexRgb(colours[1])]
  const target = count[1] >= count[0] ? [pattern, main] : [main, pattern]
  const mean = light.map((sum, k) => sum / count[k])
  const motif = count[1] >= count[0] ? 0 : 1
  for (let p = 0; p < labels.length; p++) {
    const k = labels[p]
    if (k < 0 || k > 1) continue // background, shadow or outside the sweater
    // At the outline a "motif" pixel is usually edge shading, a cuff or the hem: give it the body colour.
    const as = k === motif && !deep[p] ? 1 - motif : k
    const i = p * 4
    const shade = lum(data[i], data[i + 1], data[i + 2]) / Math.max(1, mean[k])
    for (let c = 0; c < 3; c++) data[i + c] = Math.min(255, target[as][c] * shade)
  }
  return true
}

// Switched off: on real AI photos the repaint turned knit shading and shadows into speckles, which also
// spoiled the motif traced from the photo. The photo is shown as the model made it. recolourPixels stays
// (and is tested) for a later, gentler version.
const REPAINT = false

// Browser only: a photo (data URL) in, the repainted photo (JPEG data URL) out.
export async function recolourPhoto(src, colours) {
  if (!REPAINT) return src
  const image = new Image()
  image.src = src
  await image.decode()
  // The card shows the photo about 420 pixels wide, so repaint a 640-pixel copy: same look, about half the work.
  const scale = Math.min(1, 640 / image.naturalWidth)
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(image.naturalWidth * scale)
  canvas.height = Math.round(image.naturalHeight * scale)
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  ctx.drawImage(image, 0, 0, canvas.width, canvas.height)
  const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height)
  if (!recolourPixels(pixels.data, canvas.width, canvas.height, colours)) return src
  ctx.putImageData(pixels, 0, 0)
  return canvas.toDataURL('image/jpeg', 0.92)
}
