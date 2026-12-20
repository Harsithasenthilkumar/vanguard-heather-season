// The design request, and the rules that keep it inside what a style and level allow.
// Pure functions only, so they can be tested without a browser.

export const YARNS = [
  { name: 'DK', sts: 22, rows: 30 },
  { name: 'Worsted', sts: 19, rows: 26 },
  { name: 'Aran', sts: 17, rows: 23 },
]

export const PHRASE_LIMIT = 24
export const PHRASE_CHARACTERS = /[^A-Za-z0-9 !'.,\-?♥]/g

export const DEFAULT_REQUEST = {
  chest_cm: 96,
  ease_cm: 10,
  gauge: { sts: 22, rows: 30 },
  colours: ['#222c48', '#f0dcc3'],
  motif: 'snowflake',
  bands: 3,
  scale: 'S',
  level: 'intermediate',
  style: 'men-crew',
  garment: 'yoke',
}

export function motifKind(motif) {
  if (typeof motif === 'string') return 'library'
  if (motif && 'text' in motif) return 'phrase'
  if (motif && 'ai' in motif) return 'ai'
  if (motif && 'picture' in motif) return 'picture'
  return 'custom'
}

export function allowedMotifs(levelRules, libraryMotifs) {
  return levelRules.motifs ? libraryMotifs.filter((name) => levelRules.motifs.includes(name)) : libraryMotifs
}

// Move bands, scale and motif to the nearest choice the level allows. Never adds anything new.
export function fitToLevel(request, levelRules, libraryMotifs) {
  const next = { ...request }
  if (!levelRules.bands.includes(next.bands)) next.bands = levelRules.bands[0]
  if (!levelRules.scales.includes(next.scale)) next.scale = levelRules.scales[0]
  const kind = motifKind(next.motif)
  const motifs = allowedMotifs(levelRules, libraryMotifs)
  if ((kind === 'library' && !motifs.includes(next.motif)) || (kind === 'phrase' && !levelRules.text)) {
    next.motif = motifs[0]
  }
  return next
}

// Another round-yoke style of the same group: keeps the size, takes the style's ease and neckline.
export function applyStyle(request, style) {
  const { neck: _, ...rest } = request
  return { ...rest, style: style.key, ease_cm: style.default_ease_cm }
}

export function cleanPhrase(text) {
  return text.replace(PHRASE_CHARACTERS, '').replace(/ {2,}/g, ' ').slice(0, PHRASE_LIMIT)
}

const DROP_LABELS = {
  chest: 'Finished chest', length: 'Length', armhole_depth: 'Armhole depth', sleeve_top: 'Sleeve top',
  cuff: 'Cuff', sleeve_length: 'Sleeve length', neck_width: 'Neck width', front_neck_depth: 'Front neck depth',
}

// Finished measurements for the table under the chart, from the engine's reply.
export function finishedSizes(result, gauge) {
  if (result.garment === 'drop') {
    return Object.entries(result.finished_cm).map(([key, value]) => ({ label: DROP_LABELS[key], value }))
  }
  return measurements(result.counts, gauge)
}

export function measurements(counts, gauge) {
  const cm = (stitches) => Math.round((stitches / gauge.sts) * 100) / 10
  return [
    { label: 'Finished chest', value: cm(counts.body) },
    { label: 'Neck opening', value: cm(counts.neck) },
    { label: 'Upper arm', value: cm(counts.upper_sleeve) },
    { label: 'Wrist', value: cm(counts.wrist) },
  ]
}
