// Requests for the two garments, and moving a design from one garment to the other.
// Pure functions, so they can be tested without a browser.

import { DEFAULT_REQUEST, fitToLevel, motifKind } from './request.js'

export const DROP_EASE = { women: 15, men: 15, kids: 8 }
export const YOKE_STYLE_FOR = { women: 'women-rollneck', men: 'men-crew', kids: 'kids-classic' }
const SHARED = ['gauge', 'colours', 'motif', 'scale', 'level']

function shared(request) {
  return Object.fromEntries(SHARED.map((key) => [key, request[key]]))
}

export function groupOf(request, options) {
  if (request.garment === 'drop') return request.group
  return options.styles.find((s) => s.key === request.style).group
}

export function chestOf(request, options) {
  if (request.garment === 'drop' && request.size) {
    return options.sizes[request.group].find((s) => s.key === request.size).chest_cm
  }
  return request.chest_cm
}

export function necklinesFor(group, options) {
  return Object.entries(options.necklines).filter(([, n]) => n.groups.includes(group)).map(([key]) => key)
}

export function canKnitYoke(chest, options) {
  return chest >= options.yoke_min_chest_cm
}

// A drop-shoulder request. Give a size key, or a chest for custom measurements.
export function makeDrop({ group, size = null, chest = null, measurements = {}, neckline = 'crew',
  placement = 'centre', base = DEFAULT_REQUEST, options }) {
  const request = { ...shared(base), garment: 'drop', group, ease_cm: DROP_EASE[group], placement, measurements }
  request.neckline = necklinesFor(group, options).includes(neckline) ? neckline : 'crew'
  if (size) request.size = size
  else request.chest_cm = chest
  if (motifKind(request.motif) === 'custom' && request.level !== 'expert') request.motif = options.motifs[0]
  return request
}

// A round-yoke request.
export function makeYoke({ style, chest, neck = null, base = DEFAULT_REQUEST, options }) {
  const spec = options.styles.find((s) => s.key === style)
  const request = { ...shared(base), garment: 'yoke', style, chest_cm: chest, ease_cm: spec.default_ease_cm,
    bands: base.bands ?? 3 }
  if (neck && neck !== spec.neck) request.neck = neck
  return fitToLevel(request, options.levels[request.level], options.motifs)
}

// Same colours, motif, yarn and level on the other garment. Returns null if the size can't be a round yoke.
export function switchGarment(request, garment, options) {
  if ((request.garment ?? 'yoke') === garment) return request
  const group = groupOf(request, options)
  const chest = chestOf(request, options)
  if (garment === 'drop') {
    const sizeKey = options.sizes[group].find((s) => s.chest_cm === chest)?.key ?? null
    return makeDrop({ group, size: sizeKey, chest, base: request, options })
  }
  if (!canKnitYoke(chest, options)) return null
  return makeYoke({ style: YOKE_STYLE_FOR[group], chest, base: request, options })
}

// The style name the AI routes expect: a yoke style key, or a drop-shoulder label.
export function photoStyle(request) {
  return request.garment === 'drop' ? `drop-${request.group}` : request.style
}

export function aiStyle(request) {
  return request.garment === 'drop' ? 'drop' : request.style
}

// The charts to show for a design: the yoke's bands, or the flat sweater's one duplicate-stitch chart.
export function chartsOf(result) {
  if (result.garment !== 'drop') {
    return result.bands.map((band) => ({ band, title: band.kind === 'main' ? 'Main motif' : 'Border band',
      detail: `${band.stitches} stitches · ${band.tile_width}-stitch repeat × ${band.repeats} · ${band.chart.length} rounds` }))
  }
  const chart = result.motif_chart
  const copies = result.places.length
  return [{
    band: { kind: 'main', stitches: chart[0].length, tile_width: chart[0].length, repeats: 1, chart, catch_stitches: [] },
    title: 'Duplicate-stitch chart',
    detail: `${chart[0].length} × ${chart.length} stitches · ${copies} ${copies === 1 ? 'copy' : 'copies'} · ${result.duplicate_stitches} stitches to embroider`,
  }]
}

// Words for the AI photo prompt: what the motif is and where it goes, so the photo matches the design.
// What the AI photo should show: the motif's name, where it sits, which side we're looking at and how wide
// the motif really is next to the body, so the photo doesn't invent a bigger design.
export function photoDetails(request, result, view = 'front') {
  const details = {}
  const motif = request.motif
  if (typeof motif === 'string') details.motif = motif
  else if (motif && 'text' in motif) details.motif = `the words "${motif.text.toUpperCase()}"`
  else if (request.motif_label) details.motif = request.motif_label
  const neck = request.garment === 'drop' ? request.neckline : request.neck
  if (neck) details.neck = neck
  if (request.garment === 'drop') {
    details.placement = request.placement
    details.view = view
    const width = result?.motif_chart?.[0]?.length
    if (width && result.counts?.cast_on) details.motif_share = Math.min(1, width / result.counts.cast_on)
  }
  return details
}

// How wide a traced AI picture is: the flat sweater has room for more detail.
export function pictureSize(request) {
  return request.garment === 'drop' ? { cols: 21, rows: 21 } : { cols: 15, rows: 15 }
}
