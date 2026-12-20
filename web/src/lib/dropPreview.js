// Knitted-look preview of the drop-shoulder sweater, drawn to the engine's real proportions:
// one stitch is one V, every motif sits exactly where the pattern puts it.

import { rgb, seededRandom, stitch } from './preview.js'

const WIDTH = 760
const HEIGHT = 600
const SLEEVE_ANGLE = (52 * Math.PI) / 180 // below horizontal, as if laid flat
const MARGIN = 26

function poly(ctx, points) {
  ctx.moveTo(points[0][0], points[0][1])
  for (const [x, y] of points.slice(1)) ctx.lineTo(x, y)
  ctx.closePath()
}

// Stitch-accurate knit texture inside whatever is clipped.
function knit(ctx, random, colour, box, w, h) {
  ctx.fillStyle = rgb(colour, 0.9)
  ctx.fillRect(box.x, box.y, box.w, box.h)
  for (let y = box.y; y < box.y + box.h + h; y += h) {
    for (let x = box.x; x < box.x + box.w + w; x += w) stitch(ctx, random, x, y, 0, w, h * 1.15, colour)
  }
}

function rib(ctx, colour, box) {
  ctx.fillStyle = rgb(colour, 0.84)
  ctx.fillRect(box.x, box.y, box.w, box.h)
  ctx.fillStyle = rgb(colour, 0.7)
  for (let x = box.x; x < box.x + box.w; x += 5) ctx.fillRect(x, box.y, 1.6, box.h)
}

// Geometry in pixels, from the stitch counts.
function layout(result, gauge) {
  const c = result.counts
  const k = gauge.sts / gauge.rows // a row is this much of a stitch's width
  const armhole = c.length_rows - c.armhole_marker_row
  const sleeveLen = c.sleeve_rows * k
  const reach = sleeveLen * Math.cos(SLEEVE_ANGLE) + (c.sleeve_cast_on / 2) * Math.sin(SLEEVE_ANGLE)
  const collar = c.neck.band_rows * k * 0.6
  const widthSts = c.cast_on + 2 * reach
  const heightSts = Math.max(c.length_rows * k, armhole * k / 2 + sleeveLen * Math.sin(SLEEVE_ANGLE) + c.sleeve_cast_on) + collar
  const s = Math.min((WIDTH - 2 * MARGIN) / widthSts, (HEIGHT - 2 * MARGIN) / heightSts)
  const bodyW = c.cast_on * s
  const bodyH = c.length_rows * k * s
  const x0 = (WIDTH - bodyW) / 2
  const y0 = MARGIN + collar * s + Math.max(0, (HEIGHT - 2 * MARGIN - heightSts * s) / 2)
  return { c, k, s, row: k * s, x0, y0, bodyW, bodyH, armholeH: armhole * k * s, sleeveLen: sleeveLen * s }
}

function sleeveFrame(g, side) {
  // side -1 = viewer's left sleeve, +1 = right. Origin at the middle of the sleeve top, axis along the sleeve.
  const top = side < 0 ? g.x0 : g.x0 + g.bodyW
  const mid = [top, g.y0 + g.armholeH / 2]
  const dir = [side * Math.cos(SLEEVE_ANGLE), Math.sin(SLEEVE_ANGLE)]
  const normal = [-dir[1], dir[0]]
  return { mid, dir, normal, top }
}

function sleevePoints(g, side) {
  const { mid, dir, normal, top } = sleeveFrame(g, side)
  const cuff = [mid[0] + dir[0] * g.sleeveLen, mid[1] + dir[1] * g.sleeveLen]
  const half = (g.c.sleeve_cast_on * g.s) / 2
  return {
    shape: [[top, g.y0], [cuff[0] - normal[0] * half * side, cuff[1] - normal[1] * half * side],
      [cuff[0] + normal[0] * half * side, cuff[1] + normal[1] * half * side], [top, g.y0 + g.armholeH]],
    cuff, half,
  }
}

// closed: the hole to fill; open: just the cut edge, where the neckband goes.
function neckShape(ctx, g, neckline, view, closed) {
  const n = g.c.neck
  const cx = WIDTH / 2
  const w = n.width * g.s
  const top = g.y0
  const depth = view === 'back' || neckline === 'boat'
    ? Math.max(3, (neckline === 'boat' ? n.band_rows * 0.5 : n.back_depth_rows) * g.row)
    : n.front_depth_rows * g.row
  ctx.beginPath()
  if (view === 'front' && neckline === 'v') {
    ctx.moveTo(cx - w / 2, top)
    ctx.lineTo(cx, top + depth)
    ctx.lineTo(cx + w / 2, top)
  } else if (view === 'front' && neckline === 'square') {
    ctx.moveTo(cx - w / 2, top)
    ctx.lineTo(cx - w / 2, top + depth)
    ctx.lineTo(cx + w / 2, top + depth)
    ctx.lineTo(cx + w / 2, top)
  } else {
    ctx.ellipse(cx, top, w / 2, depth, 0, Math.PI, 0, true)
  }
  if (closed) ctx.closePath()
}

function drawMotif(ctx, random, chart, x, y, g, colour) {
  chart.forEach((cells, r) => cells.forEach((on, col) => {
    if (on) stitch(ctx, random, x + (col + 0.5) * g.s, y + (r + 0.5) * g.row, 0, g.s, g.row * 1.15, colour)
  }))
}

function drawSleeveMotif(ctx, random, chart, place, g, side, colour) {
  const { mid, dir } = sleeveFrame(g, side)
  const h = chart.length * g.row
  const fromTop = g.sleeveLen - (place.row * g.row + h) // distance from the sleeve top to the motif top
  ctx.save()
  ctx.translate(mid[0] + dir[0] * (fromTop + h / 2), mid[1] + dir[1] * (fromTop + h / 2))
  ctx.rotate(Math.atan2(dir[1], dir[0]) - Math.PI / 2) // the chart's top points at the sleeve top
  drawMotif(ctx, random, chart, (-chart[0].length * g.s) / 2, -h / 2, g, colour)
  ctx.restore()
}

// view: 'front' or 'back'. request is the drop-shoulder request, result its POST /design reply.
export function drawDropPreview(canvas, result, request, view = 'front') {
  canvas.width = WIDTH
  canvas.height = HEIGHT
  const ctx = canvas.getContext('2d')
  ctx.clearRect(0, 0, WIDTH, HEIGHT)
  const random = seededRandom(11)
  const [pattern, main] = request.colours
  const g = layout(result, request.gauge)
  const left = sleevePoints(g, -1)
  const right = sleevePoints(g, 1)
  const silhouette = () => {
    ctx.beginPath()
    ctx.rect(g.x0, g.y0, g.bodyW, g.bodyH)
    poly(ctx, left.shape)
    poly(ctx, right.shape)
  }

  for (const [shift, alpha] of [[10, 0.03], [6, 0.04], [3, 0.05]]) {
    ctx.save()
    ctx.translate(shift * 0.6, shift)
    silhouette()
    ctx.fillStyle = `rgba(0,0,0,${alpha})`
    ctx.fill('nonzero')
    ctx.restore()
  }

  ctx.save()
  silhouette()
  ctx.clip('nonzero')
  knit(ctx, random, main, { x: 0, y: g.y0, w: WIDTH, h: HEIGHT - g.y0 }, Math.max(2, g.s), Math.max(1.6, g.row))
  rib(ctx, main, { x: g.x0, y: g.y0 + g.bodyH - g.c.hem_rows * g.row, w: g.bodyW, h: g.c.hem_rows * g.row })
  for (const [sleeve, side] of [[left, -1], [right, 1]]) {
    const { dir } = sleeveFrame(g, side)
    ctx.save()
    ctx.translate(sleeve.cuff[0], sleeve.cuff[1])
    ctx.rotate(Math.atan2(dir[1], dir[0]) - Math.PI / 2)
    rib(ctx, main, { x: -sleeve.half, y: -g.c.cuff_rows * g.row, w: sleeve.half * 2, h: g.c.cuff_rows * g.row + 2 })
    ctx.restore()
  }

  const h = result.motif_chart.length
  const w = result.motif_chart[0].length
  for (const place of result.places) {
    if (place.piece === 'sleeve') {
      drawSleeveMotif(ctx, random, result.motif_chart, place, g, -1, pattern)
      drawSleeveMotif(ctx, random, result.motif_chart, place, g, 1, pattern)
    } else if (place.piece === view) {
      const x = g.x0 + (g.c.cast_on - place.stitch - w) * g.s
      const y = g.y0 + g.bodyH - (place.row + h) * g.row
      drawMotif(ctx, random, result.motif_chart, x, y, g, pattern)
    }
  }
  ctx.restore()

  // Neck: the inside of the back shows through, then the band or collar.
  const n = g.c.neck
  const band = Math.max(3, n.band_rows * g.row)
  const neckline = request.neckline
  if (neckline === 'mock' || neckline === 'turtle') {
    const tube = neckline === 'turtle' ? band * 0.55 : band
    const tw = n.width * g.s * 1.02
    rib(ctx, main, { x: WIDTH / 2 - tw / 2, y: g.y0 - tube, w: tw, h: tube + 4 })
    ctx.strokeStyle = rgb(main, 0.6)
    ctx.lineWidth = 1
    ctx.strokeRect(WIDTH / 2 - tw / 2, g.y0 - tube, tw, tube + 4)
    if (neckline === 'turtle') {
      ctx.fillStyle = rgb(main, 0.78)
      ctx.fillRect(WIDTH / 2 - tw / 2 - 2, g.y0 - tube, tw + 4, 4)
    }
  } else {
    neckShape(ctx, g, neckline, view, true)
    ctx.fillStyle = rgb(main, 0.6)
    ctx.fill()
    neckShape(ctx, g, neckline, view, false)
    ctx.strokeStyle = rgb(main, 0.8)
    ctx.lineWidth = Math.min(band, 9)
    ctx.lineJoin = 'round'
    ctx.stroke()
  }

  if (n.shoulder_opening && view === 'front') {
    const bx = WIDTH / 2 + (n.width * g.s) / 2 + ((g.bodyW - n.width * g.s) / 2) * 0.5
    for (const dx of [-8, 8]) {
      ctx.beginPath()
      ctx.arc(bx + dx, g.y0 + 4, 3.2, 0, Math.PI * 2)
      ctx.fillStyle = rgb(pattern, 1)
      ctx.fill()
    }
  }

  silhouette()
  ctx.strokeStyle = rgb(main, 0.65)
  ctx.lineWidth = 1
  ctx.stroke()
}

// Which view shows the design best.
export function bestView(placement) {
  return placement === 'back' ? 'back' : 'front'
}
