import { hexRgb } from './photoMotif.js'

const MASK = 200
const SMOOTH = 14

const lum = (r, g, b) => 0.299 * r + 0.587 * g + 0.114 * b

const toYcc = (r, g, b) => [
  0.299 * r + 0.587 * g + 0.114 * b,
  -0.169 * r - 0.331 * g + 0.5 * b,
  0.5 * r - 0.419 * g - 0.081 * b,
]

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
          sum[0] += data[i]
          sum[1] += data[i + 1]
          sum[2] += data[i + 2]
          n++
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

function blurMask(mask, mw, mh) {
  const out = new Float32Array(mw * mh)
  for (let y = 0; y < mh; y++) {
    for (let x = 0; x < mw; x++) {
      let sum = 0
      let count = 0
      for (let dy = -1; dy <= 1; dy++) {
        const ny = y + dy
        if (ny < 0 || ny >= mh) continue
        for (let dx = -1; dx <= 1; dx++) {
          const nx = x + dx
          if (nx < 0 || nx >= mw) continue
          sum += mask[ny * mw + nx]
          count++
        }
      }
      out[y * mw + x] = sum / count
    }
  }
  return out
}

function sampleSoft(grid, mw, mh, x, y, w, h) {
  const fx = Math.max(0, Math.min(mw - 1, ((x + 0.5) * mw) / w - 0.5))
  const fy = Math.max(0, Math.min(mh - 1, ((y + 0.5) * mh) / h - 0.5))
  const x0 = Math.floor(fx)
  const y0 = Math.floor(fy)
  const x1 = Math.min(mw - 1, x0 + 1)
  const y1 = Math.min(mh - 1, y0 + 1)
  const tx = fx - x0
  const ty = fy - y0
  const top = grid[y0 * mw + x0] * (1 - tx) + grid[y0 * mw + x1] * tx
  const bot = grid[y1 * mw + x0] * (1 - tx) + grid[y1 * mw + x1] * tx
  return top * (1 - ty) + bot * ty
}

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
      if (!background[q] && differ(p, q) < SMOOTH) {
        background[q] = 1
        stack.push(q)
      }
    }
  }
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
      for (const q of neighbours(p, mw, size)) {
        if (!background[q] && piece[q] < 0) {
          piece[q] = id
          todo.push(q)
        }
      }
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
    mask: Uint8Array.from(piece, (id) => (id === biggest ? 1 : 0)),
    mw,
    mh,
    share: sizes[biggest] / size,
    background: back.map((v) => v / Math.max(1, backCount)),
  }
}

export function recolourPixels(data, w, h, colours) {
  const shape = sweaterMask(data, w, h)
  if (!shape || shape.share < 0.1 || shape.share > 0.9) return false
  const { mask, mw, mh } = shape
  const softMask = blurMask(mask, mw, mh)
  const EDGE = 3
  const core = Uint8Array.from(mask, (v, q) => {
    if (!v) return 0
    const qx = q % mw
    const qy = (q - qx) / mw
    for (let dy = -EDGE; dy <= EDGE; dy++) {
      const ny = qy + dy
      if (ny < 0 || ny >= mh) return 0
      for (let dx = -EDGE; dx <= EDGE; dx++) {
        const nx = qx + dx
        if (nx < 0 || nx >= mw || !mask[ny * mw + nx]) return 0
      }
    }
    return 1
  })

  const [pattern, main] = [hexRgb(colours[0]), hexRgb(colours[1])]
  const pYcc = toYcc(pattern[0], pattern[1], pattern[2])
  const mYcc = toYcc(main[0], main[1], main[2])
  const chromaSep = Math.hypot(pYcc[1] - mYcc[1], pYcc[2] - mYcc[2])
  const useChroma = chromaSep > 18
  const yWeight = useChroma ? 0.03 : 1.0

  const labels = new Int8Array(w * h).fill(-1)
  const deep = new Uint8Array(w * h)
  const alphas = new Float32Array(w * h)
  for (let p = 0; p < labels.length; p++) {
    const x = p % w
    const y = (p - x) / w
    const alpha = sampleSoft(softMask, mw, mh, x, y, w, h)
    alphas[p] = alpha
    const q = Math.floor((y * mh) / h) * mw + Math.floor((x * mw) / w)
    if (alpha > 0.05) labels[p] = 0
    deep[p] = core[q]
  }

  const bgYcc = toYcc(shape.background[0], shape.background[1], shape.background[2])
  const shYcc = toYcc(shape.background[0] * 0.6, shape.background[1] * 0.6, shape.background[2] * 0.6)
  const centres = [pYcc.slice(), mYcc.slice(), bgYcc, shYcc]
  const centresRgb = [pattern.slice(), main.slice(), shape.background.slice(), shape.background.map((v) => v * 0.6)]

  for (let round = 0; round < 6; round++) {
    const sums = centres.map(() => [0, 0, 0, 0])
    const rgbSums = centres.map(() => [0, 0, 0])
    for (let p = 0; p < labels.length; p++) {
      if (labels[p] < 0) continue
      const i = p * 4
      const [py, pcb, pcr] = toYcc(data[i], data[i + 1], data[i + 2])
      let bestK = 0
      let bestD = Infinity
      const limit = deep[p] ? 2 : 4
      for (let c = 0; c < limit; c++) {
        const dy = py - centres[c][0]
        const dcb = pcb - centres[c][1]
        const dcr = pcr - centres[c][2]
        const dist = yWeight * dy * dy + dcb * dcb + dcr * dcr
        if (dist < bestD) {
          bestD = dist
          bestK = c
        }
      }
      labels[p] = bestK
      sums[bestK][0] += py
      sums[bestK][1] += pcb
      sums[bestK][2] += pcr
      sums[bestK][3]++
      rgbSums[bestK][0] += data[i]
      rgbSums[bestK][1] += data[i + 1]
      rgbSums[bestK][2] += data[i + 2]
    }
    sums.forEach((s, k) => {
      if (s[3]) {
        centres[k] = [s[0] / s[3], s[1] / s[3], s[2] / s[3]]
        centresRgb[k] = [rgbSums[k][0] / s[3], rgbSums[k][1] / s[3], rgbSums[k][2] / s[3]]
      }
    })
  }

  let c0 = 0
  let c1 = 0
  for (let p = 0; p < labels.length; p++) {
    if (labels[p] === 0) c0++
    else if (labels[p] === 1) c1++
  }
  if (!c0 || !c1) return false

  const bodyIdx = c1 >= c0 ? 1 : 0
  const motifIdx = 1 - bodyIdx
  const bodyRgb = centresRgb[bodyIdx]
  const motifRgb = centresRgb[motifIdx]
  const bodyNorm = Math.max(1, bodyRgb[0] * bodyRgb[0] + bodyRgb[1] * bodyRgb[1] + bodyRgb[2] * bodyRgb[2])

  for (let p = 0; p < labels.length; p++) {
    if (labels[p] !== motifIdx) continue
    if (!deep[p]) {
      labels[p] = bodyIdx
      continue
    }
    if (!useChroma) continue
    const i = p * 4
    const r = data[i]
    const g = data[i + 1]
    const b = data[i + 2]
    const scale = Math.min(1.35, Math.max(0.2, (r * bodyRgb[0] + g * bodyRgb[1] + b * bodyRgb[2]) / bodyNorm))
    const dBodyRay =
      (r - bodyRgb[0] * scale) ** 2 + (g - bodyRgb[1] * scale) ** 2 + (b - bodyRgb[2] * scale) ** 2
    const dMotif = (r - motifRgb[0]) ** 2 + (g - motifRgb[1]) ** 2 + (b - motifRgb[2]) ** 2
    if (dBodyRay < dMotif * 0.85) labels[p] = bodyIdx
  }

  const count = [0, 0]
  const light = [0, 0]
  for (let p = 0; p < labels.length; p++) {
    const k = labels[p]
    if (k < 0 || k > 1) continue
    const i = p * 4
    count[k]++
    light[k] += lum(data[i], data[i + 1], data[i + 2])
  }
  if (!count[bodyIdx]) return false

  const target = bodyIdx === 1 ? [pattern, main] : [main, pattern]
  const mean = [
    count[0] ? light[0] / count[0] : 1,
    count[1] ? light[1] / count[1] : 1,
  ]

  for (let p = 0; p < labels.length; p++) {
    const as = labels[p]
    if (as < 0 || as > 1) continue
    const alpha = alphas[p]
    const i = p * 4
    const shade = Math.min(1.25, Math.max(0.45, lum(data[i], data[i + 1], data[i + 2]) / Math.max(1, mean[as])))
    for (let c = 0; c < 3; c++) {
      const repainted = Math.min(255, target[as][c] * shade)
      data[i + c] = data[i + c] * (1 - alpha) + repainted * alpha
    }
  }
  return true
}

export async function recolourPhoto(src, colours) {
  const image = new Image()
  image.src = src
  await image.decode()
  const canvas = document.createElement('canvas')
  canvas.width = image.naturalWidth
  canvas.height = image.naturalHeight
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  ctx.drawImage(image, 0, 0)
  const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height)
  if (!recolourPixels(pixels.data, canvas.width, canvas.height, colours)) return src
  ctx.putImageData(pixels, 0, 0)
  return canvas.toDataURL('image/jpeg', 0.92)
}
