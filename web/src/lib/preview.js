// Knitted-look sweater preview. Every V in the yoke is a real stitch from the engine's chart,
// so the preview shows exactly the pattern the knitter will make.

const WIDTH = 700
const HEIGHT = 760
const CENTRE = { x: 350, y: 120 }
const NECK_RADIUS = 50
const YOKE_START = 66
const YOKE_END = 226

export function rgb(hex, k = 1) {
  const c = (i) => Math.min(255, Math.round(parseInt(hex.slice(i, i + 2), 16) * k))
  return `rgb(${c(1)},${c(3)},${c(5)})`
}

export function seededRandom(seed) {
  let state = seed
  return () => {
    state = (state + 0x6d2b79f5) | 0
    let t = Math.imul(state ^ (state >>> 15), 1 | state)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

export function stitch(ctx, random, x, y, angle, w, h, colour) {
  ctx.save()
  ctx.translate(x, y)
  ctx.rotate(angle)
  for (const side of [-1, 1]) {
    ctx.save()
    ctx.translate(side * w * 0.24, 0)
    ctx.rotate(-side * 0.5)
    ctx.beginPath()
    ctx.ellipse(0, 0, w * 0.3, h * 0.62, 0, 0, Math.PI * 2)
    ctx.restore()
    ctx.fillStyle = rgb(colour, 1 + (random() - 0.5) * 0.1)
    ctx.fill()
    ctx.strokeStyle = rgb(colour, 0.72)
    ctx.lineWidth = 0.6
    ctx.stroke()
  }
  ctx.restore()
}

// A small patch of knitting, drawn once per colour and stitch size, then repeated like wallpaper.
// Drawing every stitch on every change froze the page for over a second.
const tiles = new Map()
const TILE_STITCHES = 8

function knitTile(colour, sx, sy, stitchW, stitchH, rib) {
  const key = [colour, sx, sy, stitchW, stitchH, rib].map((v) => (typeof v === 'number' ? v.toFixed(2) : v)).join('|')
  if (tiles.has(key)) return tiles.get(key)
  const tile = document.createElement('canvas')
  tile.width = Math.max(1, Math.round(TILE_STITCHES * sx))
  tile.height = Math.max(1, Math.round(TILE_STITCHES * sy))
  const ctx = tile.getContext('2d')
  const random = seededRandom(3)
  ctx.fillStyle = rgb(colour, rib ? 0.82 : 0.9)
  ctx.fillRect(0, 0, tile.width, tile.height)
  for (let r = -1; r <= TILE_STITCHES; r++) {
    for (let c = -1; c <= TILE_STITCHES; c++) {
      if (rib && c % 2) continue
      stitch(ctx, random, c * sx, r * sy, 0, stitchW, stitchH, colour)
    }
  }
  tiles.set(key, tile)
  return tile
}

// Fill a box with knitting: sx, sy = stitch spacing; stitchH = how tall each V is drawn.
export function knitFill(ctx, colour, box, sx, sy, stitchH = sy, rib = false) {
  const tile = knitTile(colour, sx, sy, sx, stitchH, rib)
  ctx.save()
  ctx.translate(box.x, box.y)
  ctx.fillStyle = ctx.createPattern(tile, 'repeat')
  ctx.fillRect(0, 0, box.w, box.h)
  ctx.restore()
}

function texture(ctx, random, colour, box, { w = 6, h = 5.2, rib = false } = {}) {
  if (rib) knitFill(ctx, colour, box, 5, 5, 6.5, true)
  else knitFill(ctx, colour, box, w, h)
}

function bodyPath(ctx, style) {
  const hem = style.cropped ? 520 : 650
  const balloon = style.sleeve === 'balloon'
  ctx.beginPath()
  ctx.moveTo(300, 98)
  ctx.bezierCurveTo(280, 102, 262, 108, 246, 118)
  ctx.lineTo(150, 156)
  if (balloon) {
    ctx.bezierCurveTo(40, 300, 40, 400, 70, 470)
    ctx.lineTo(150, 492)
    ctx.bezierCurveTo(180, 400, 200, 330, 210, 300)
  } else {
    ctx.lineTo(52, 486)
    ctx.lineTo(146, 510)
    ctx.lineTo(210, 300)
  }
  ctx.lineTo(208, hem)
  ctx.lineTo(492, hem)
  ctx.lineTo(490, 300)
  if (balloon) {
    ctx.bezierCurveTo(500, 330, 520, 400, 550, 492)
    ctx.lineTo(630, 470)
    ctx.bezierCurveTo(660, 400, 660, 300, 550, 156)
  } else {
    ctx.lineTo(554, 510)
    ctx.lineTo(648, 486)
    ctx.lineTo(550, 156)
  }
  ctx.lineTo(454, 118)
  ctx.bezierCurveTo(438, 108, 420, 102, 400, 98)
  ctx.closePath()
}

function yokeRounds(result) {
  const plain = 8
  const order =
    result.bands.length === 3
      ? [plain, 0, plain, 1, plain, 2, plain + 11]
      : [plain * 2, 0, plain * 4 - 2]
  // Even positions are plain rounds (a count), odd positions are a band index.
  const rounds = []
  order.forEach((item, index) => {
    const isBand = index % 2 === 1
    if (isBand) {
      const band = result.bands[item]
      band.chart.forEach((_, row) => rounds.push({ band, row }))
    } else {
      for (let i = 0; i < item; i++) rounds.push(null)
    }
  })
  return rounds
}

function drawYoke(ctx, random, result, colours) {
  const rounds = yokeRounds(result)
  const counts = [result.increases[0].before, ...result.increases.map((inc) => inc.after)]
  const n = rounds.length
  rounds.forEach((round, i) => {
    const r0 = YOKE_START + ((YOKE_END - YOKE_START) * i) / n
    const r1 = YOKE_START + ((YOKE_END - YOKE_START) * (i + 1)) / n
    const radius = (r0 + r1) / 2
    const total = round ? round.band.stitches : counts[Math.min(counts.length - 1, 1 + Math.floor((i * (counts.length - 1)) / n))]
    const half = Math.floor(total / 2)
    for (let s = -2; s < half + 2; s++) {
      const angle = (Math.PI * (s + 0.5)) / half
      // Seen from the front, stitch s moves right to left, so the chart is read from its last column back.
      const width = round?.band.tile_width
      const tileValue = round && round.band.chart[round.row][width - 1 - (((s % width) + width) % width)]
      const colour = tileValue ? colours[0] : colours[1]
      stitch(
        ctx, random,
        CENTRE.x + radius * Math.cos(angle), CENTRE.y + radius * Math.sin(angle),
        angle - Math.PI / 2, ((Math.PI * radius) / half) * 1.05, (r1 - r0) * 1.15, colour,
      )
    }
  })
}

function polygon(ctx, points) {
  ctx.beginPath()
  ctx.moveTo(...points[0])
  points.slice(1).forEach((p) => ctx.lineTo(...p))
  ctx.closePath()
}

function boxOf(points) {
  const xs = points.map((p) => p[0])
  const ys = points.map((p) => p[1])
  return { x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys) }
}

function patch(ctx, random, points, colour, kind) {
  ctx.save()
  polygon(ctx, points)
  ctx.clip()
  texture(ctx, random, colour, boxOf(points), kind === 'rib' ? { rib: true } : { w: 6.5, h: 5.6 })
  ctx.restore()
  polygon(ctx, points)
  ctx.strokeStyle = 'rgba(0,0,0,0.22)'
  ctx.lineWidth = 1
  ctx.stroke()
}

function frillPoints(x0, x1, y, depth, flare, waves) {
  const points = [[x0, y], [x1, y]]
  for (let i = 0; i <= waves * 10; i++) {
    const t = 1 - i / (waves * 10)
    points.push([x0 + (x1 - x0) * t + (t - 0.5) * flare, y + depth + 5 * Math.sin(t * waves * 2 * Math.PI)])
  }
  return points
}

function lipPoints(x0, x1, y, h) {
  const points = [[x0 - 3, y]]
  for (let t = 0; t <= 20; t++) points.push([x0 + ((x1 - x0) * t) / 20, y - 3 * Math.sin((Math.PI * t) / 20)])
  points.push([x1 + 3, y])
  for (let t = 0; t <= 20; t++) points.push([x1 - ((x1 - x0) * t) / 20, y + h + 3 * Math.sin((Math.PI * t) / 20)])
  return points
}

function drawNeck(ctx, random, style, colour) {
  if (style.neck === 'mock' || style.neck === 'turtle') {
    const height = style.neck === 'mock' ? 34 : 58
    const top = CENTRE.y - 18 - height
    const collar = () => {
      ctx.beginPath()
      ctx.moveTo(CENTRE.x - NECK_RADIUS - 2, top + 6)
      ctx.lineTo(CENTRE.x - NECK_RADIUS - 2, CENTRE.y)
      ctx.arc(CENTRE.x, CENTRE.y, NECK_RADIUS + 2, Math.PI, 0, true)
      ctx.lineTo(CENTRE.x + NECK_RADIUS + 2, top + 6)
      ctx.bezierCurveTo(CENTRE.x + NECK_RADIUS, top + 14, CENTRE.x - NECK_RADIUS, top + 14, CENTRE.x - NECK_RADIUS - 2, top + 6)
      ctx.closePath()
    }
    ctx.save()
    collar()
    ctx.clip()
    texture(ctx, random, colour, { x: CENTRE.x - 60, y: top - 10, w: 120, h: CENTRE.y + NECK_RADIUS - top + 20 }, { rib: true })
    ctx.restore()
    collar()
    ctx.strokeStyle = 'rgba(0,0,0,0.25)'
    ctx.stroke()
    ctx.beginPath()
    ctx.ellipse(CENTRE.x, top + 6, NECK_RADIUS, 9, 0, 0, Math.PI * 2)
    ctx.fillStyle = rgb(colour, 0.62)
    ctx.fill()
    ctx.stroke()
    if (style.neck === 'turtle') {
      const fold = top + height * 0.55
      ctx.beginPath()
      ctx.moveTo(CENTRE.x - NECK_RADIUS - 4, fold)
      ctx.bezierCurveTo(CENTRE.x - NECK_RADIUS, fold + 12, CENTRE.x + NECK_RADIUS, fold + 12, CENTRE.x + NECK_RADIUS + 4, fold)
      ctx.strokeStyle = 'rgba(0,0,0,0.35)'
      ctx.lineWidth = 1.6
      ctx.stroke()
    }
  } else if (style.neck === 'rolled') {
    ctx.beginPath()
    ctx.arc(CENTRE.x, CENTRE.y, NECK_RADIUS + 7, -0.02 * Math.PI, Math.PI * 1.02)
    ctx.arc(CENTRE.x, CENTRE.y, NECK_RADIUS - 3, Math.PI * 1.02, -0.02 * Math.PI, true)
    ctx.closePath()
    ctx.fillStyle = rgb(colour, 0.86)
    ctx.fill()
    ctx.strokeStyle = 'rgba(0,0,0,0.2)'
    ctx.stroke()
  }
}

function drawEdges(ctx, random, style, colour) {
  const hem = style.cropped ? 520 : 650
  if (style.hem === 'rib') patch(ctx, random, [[208, hem - 34], [492, hem - 34], [492, hem], [208, hem]], colour, 'rib')
  else if (style.hem === 'frill') patch(ctx, random, frillPoints(208, 492, hem - 2, 40, 80, 9), colour, 'frill')
  else patch(ctx, random, lipPoints(208, 492, hem - 14, 14), colour, 'rolled')

  const cuffs = style.sleeve === 'balloon'
    ? [[[70, 470], [150, 492]], [[550, 492], [630, 470]]]
    : [[[52, 486], [146, 510]], [[554, 510], [648, 486]]]
  for (const [p0, p1] of cuffs) {
    const left = Math.min(p0[0], p1[0])
    const right = Math.max(p0[0], p1[0])
    if (style.cuff === 'rib') {
      const sign = p0[0] < CENTRE.x ? 1 : -1
      patch(ctx, random, [p0, p1, [p1[0] + sign * 9, p1[1] - 30], [p0[0] + sign * 9, p0[1] - 30]], colour, 'rib')
    } else if (style.cuff === 'frill') {
      patch(ctx, random, frillPoints(left, right, Math.min(p0[1], p1[1]) + 4, 32, 40, 4), colour, 'frill')
    } else {
      patch(ctx, random, lipPoints(left, right, (p0[1] + p1[1]) / 2 - 10, 11), colour, 'rolled')
    }
  }
}

// Draws into the canvas. style comes from GET /options, result from POST /design.
export function drawPreview(canvas, result, style, colours) {
  canvas.width = WIDTH
  canvas.height = HEIGHT
  const ctx = canvas.getContext('2d')
  const random = seededRandom(7)
  const [patternColour, background] = colours
  ctx.clearRect(0, 0, WIDTH, HEIGHT) // transparent, so the card's own background shows through
  ctx.save()
  if (style.group === 'kids') {
    ctx.translate(350, 110)
    ctx.scale(0.8, 0.8)
    ctx.translate(-350, -70)
  }
  for (const [shift, alpha] of [[10, 0.03], [6, 0.04], [3, 0.05]]) {
    ctx.save()
    ctx.translate(shift * 0.6, shift)
    bodyPath(ctx, style)
    ctx.fillStyle = `rgba(0,0,0,${alpha})`
    ctx.fill()
    ctx.restore()
  }
  ctx.save()
  bodyPath(ctx, style)
  ctx.clip()
  texture(ctx, random, background, { x: 0, y: 40, w: WIDTH, h: HEIGHT })
  drawYoke(ctx, random, result, [patternColour, background])
  ctx.beginPath()
  ctx.moveTo(CENTRE.x - NECK_RADIUS, CENTRE.y - 30)
  ctx.lineTo(CENTRE.x - NECK_RADIUS, CENTRE.y)
  ctx.arc(CENTRE.x, CENTRE.y, NECK_RADIUS, Math.PI, 0, true)
  ctx.lineTo(CENTRE.x + NECK_RADIUS, CENTRE.y - 30)
  ctx.closePath()
  ctx.fillStyle = rgb(background, 0.7)
  ctx.fill()
  ctx.restore()
  drawNeck(ctx, random, style, background)
  drawEdges(ctx, random, style, background)
  bodyPath(ctx, style)
  ctx.strokeStyle = 'rgba(0,0,0,0.25)'
  ctx.lineWidth = 1
  ctx.stroke()
  ctx.restore()
}

// The preview as a JPEG on a plain light background (JPEG has no transparency), for the AI photo.
export function previewJpeg(canvas) {
  const flat = document.createElement('canvas')
  flat.width = canvas.width
  flat.height = canvas.height
  const ctx = flat.getContext('2d')
  ctx.fillStyle = '#eef3f8'
  ctx.fillRect(0, 0, flat.width, flat.height)
  ctx.drawImage(canvas, 0, 0)
  return flat.toDataURL('image/jpeg', 0.9)
}
