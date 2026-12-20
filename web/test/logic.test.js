import test from 'node:test'
import assert from 'node:assert/strict'
import { applyStyle, cleanPhrase, fitToLevel, finishedSizes, measurements, DEFAULT_REQUEST } from '../src/lib/request.js'
import { contrastRatio } from '../src/lib/contrast.js'
import { makeDrop, makeYoke, switchGarment, photoStyle, aiStyle, necklinesFor } from '../src/lib/garment.js'
import { fillPronouns, quizBody, cleanObsessions } from '../src/lib/surprise.js'

const LEVELS = {
  beginner: { float_limit: 3, bands: [1], scales: ['S'], motifs: ['hearts', 'diamonds', 'pine', 'paw'], custom: false, text: false },
  intermediate: { float_limit: 5, bands: [1, 3], scales: ['S', 'M'], motifs: null, custom: false, text: true },
  expert: { float_limit: 7, bands: [1, 3], scales: ['S', 'M', 'L'], motifs: null, custom: true, text: true },
}
const OPTIONS = {
  levels: LEVELS,
  motifs: ['hearts', 'reindeer', 'snowflake'],
  styles: [
    { key: 'men-crew', group: 'men', default_ease_cm: 10, neck: 'rib' },
    { key: 'women-rollneck', group: 'women', default_ease_cm: 12, neck: 'rolled' },
    { key: 'kids-classic', group: 'kids', default_ease_cm: 8, neck: 'rib' },
  ],
  necklines: { crew: { groups: ['women', 'men', 'kids'] }, boat: { groups: ['women', 'kids'] } },
  sizes: { women: [{ key: 'M', chest_cm: 94 }], men: [{ key: 'L', chest_cm: 109 }], kids: [{ key: '0-4m', chest_cm: 40.5 }] },
  yoke_min_chest_cm: 45,
}

test('fitToLevel moves choices inside what a beginner may knit', () => {
  const next = fitToLevel({ ...DEFAULT_REQUEST, bands: 3, scale: 'M', motif: 'snowflake' }, LEVELS.beginner, OPTIONS.motifs)
  assert.deepEqual([next.bands, next.scale, next.motif], [1, 'S', 'hearts'])
  const phrase = fitToLevel({ ...DEFAULT_REQUEST, motif: { text: 'WOOF' } }, LEVELS.beginner, OPTIONS.motifs)
  assert.equal(phrase.motif, 'hearts')
})

test('fitToLevel leaves allowed choices alone', () => {
  const request = { ...DEFAULT_REQUEST, motif: { ai: ['..#..'] } }
  assert.deepEqual(fitToLevel(request, LEVELS.beginner, OPTIONS.motifs).motif, { ai: ['..#..'] })
})

test('another style keeps the size and drops a swapped neckline', () => {
  const next = applyStyle({ ...DEFAULT_REQUEST, neck: 'turtle' }, OPTIONS.styles[0])
  assert.equal(next.chest_cm, DEFAULT_REQUEST.chest_cm)
  assert.equal(next.neck, undefined)
})

test('phrases keep only knittable characters', () => {
  assert.equal(cleanPhrase('I ♥ my dog €€ <b>'), 'I ♥ my dog b')
  assert.equal(cleanPhrase('x'.repeat(40)).length, 24)
})

test('measurements come from stitch counts, or the engine for the flat sweater', () => {
  const rows = measurements({ body: 228, neck: 92, upper_sleeve: 76, wrist: 46 }, { sts: 22, rows: 30 })
  assert.equal(rows[0].value, 103.6)
  const drop = finishedSizes({ garment: 'drop', finished_cm: { chest: 109.1, length: 58.7 } }, { sts: 22, rows: 30 })
  assert.deepEqual(drop[1], { label: 'Length', value: 58.7 })
})

test('contrast flags colours that are too close', () => {
  assert.ok(contrastRatio('#222c48', '#f0dcc3') > 3)
  assert.ok(contrastRatio('#f0dcc3', '#fffafa') < 3)
})

test('a design moves between garments and keeps its colours and motif', () => {
  const drop = switchGarment({ ...DEFAULT_REQUEST, style: 'women-rollneck', chest_cm: 94 }, 'drop', OPTIONS)
  assert.equal(drop.garment, 'drop')
  assert.equal(drop.size, 'M')
  assert.deepEqual(drop.colours, DEFAULT_REQUEST.colours)
  const back = switchGarment(drop, 'yoke', OPTIONS)
  assert.equal(back.style, 'women-rollneck')
  assert.equal(back.chest_cm, 94)
})

test('a newborn size cannot become a round yoke', () => {
  const baby = makeDrop({ group: 'kids', size: '0-4m', options: OPTIONS })
  assert.equal(switchGarment(baby, 'yoke', OPTIONS), null)
})

test('men are never offered a neckline that is not theirs', () => {
  assert.deepEqual(necklinesFor('men', OPTIONS), ['crew'])
  assert.equal(makeDrop({ group: 'men', size: 'L', neckline: 'boat', options: OPTIONS }).neckline, 'crew')
})

test('the AI routes get the right style name', () => {
  const drop = makeDrop({ group: 'kids', size: '0-4m', options: OPTIONS })
  assert.equal(photoStyle(drop), 'drop-kids')
  assert.equal(aiStyle(drop), 'drop')
  const yoke = makeYoke({ style: 'men-crew', chest: 100, neck: 'turtle', options: OPTIONS })
  assert.equal(yoke.neck, 'turtle')
  assert.equal(aiStyle(yoke), 'men-crew')
})

test('quiz wording fits who it is for', () => {
  const pronouns = { they: 'you', their: 'your', them: 'you', Their: 'Your' }
  assert.equal(fillPronouns('{Their} Happy Place: {they} could talk to {them}', pronouns), 'Your Happy Place: you could talk to you')
})

test('the quiz sends only what was picked and filled in', () => {
  assert.deepEqual(cleanObsessions(['pet'], { pet: { kind: 'dog', name: ' ' }, music: { kind: 'pop' } }), { pet: { kind: 'dog' } })
  const body = quizBody({ forWhom: 'friend', fit: 'unisex', set: 'men', skill: 'beginner', answers: { q3: 1 },
    picked: [], details: {}, note: '  ', size: 'L', build: 'broad' }, 7)
  assert.deepEqual([body.set, body.build, body.note, body.seed], ['men', 'broad', '', 7])
})

test('the AI photo is told the motif and where it goes', async () => {
  const { photoDetails } = await import('../src/lib/garment.js')
  assert.deepEqual(photoDetails({ garment: 'drop', motif: { text: 'on repeat' }, placement: 'back' }), { motif: 'the words "ON REPEAT"', placement: 'back', view: 'front' })
  assert.deepEqual(photoDetails({ garment: 'yoke', motif: 'cat', neck: 'turtle' }), { motif: 'cat', neck: 'turtle' })
  assert.equal(photoDetails({ garment: 'drop', neckline: 'v', placement: 'chest' }).neck, 'v')
  const result = { motif_chart: [Array(21).fill(1)], counts: { cast_on: 105 } }
  assert.deepEqual(photoDetails({ garment: 'drop', motif_label: 'rhinestone', placement: 'back' }, result, 'back'),
    { motif: 'rhinestone', placement: 'back', view: 'back', motif_share: 0.2 })
  assert.deepEqual(photoDetails({ garment: 'yoke', motif: 'snowflake' }), { motif: 'snowflake' })
  assert.deepEqual(photoDetails({ garment: 'yoke', motif: { ai: ['#'] } }), {})
})

test('a dark shape on white is traced into a cropped stitch grid', async () => {
  const { otsuThreshold, traceMask } = await import('../src/lib/pictureMotif.js')
  const size = 64
  const lum = new Float32Array(size * size).fill(250)
  for (let y = 16; y < 48; y++) for (let x = 20; x < 44; x++) lum[y * size + x] = 30 // a dark block
  const t = otsuThreshold(lum)
  assert.ok(t >= 30 && t < 250)
  const rows = traceMask(Uint8Array.from(lum, (v) => (v <= t ? 1 : 0)), size, 12, 20)
  assert.equal(rows[0].length, 12)
  assert.equal(rows.length, 16) // 32 tall, 24 wide: cropped and kept in proportion
  assert.ok(rows.every((r) => r === '#'.repeat(12)))
})

test('an SVG without a size is given one, so every browser can draw it', async () => {
  const { svgDataUrl } = await import('../src/lib/pictureMotif.js')
  const plain = decodeURIComponent(svgDataUrl('<svg viewBox="0 0 100 100"></svg>'))
  assert.ok(plain.includes('<svg width="512" height="512" viewBox'))
  const sized = decodeURIComponent(svgDataUrl('<svg width="100" height="100" viewBox="0 0 100 100"></svg>'))
  assert.ok(sized.includes('<svg width="100" height="100"'))
})

test('the motif is found in an AI photo: biggest pattern shape, not the edge or a small tag far away', async () => {
  const { motifMask } = await import('../src/lib/photoMotif.js')
  const w = 120
  const h = 100
  const data = new Uint8ClampedArray(w * h * 4)
  const paint = (x0, y0, x1, y1, [r, g, b]) => {
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) data.set([r, g, b, 255], (y * w + x) * 4)
  }
  paint(0, 0, w, h, [150, 150, 158]) // grey studio background, a little darker than the yarn
  paint(0, 0, 6, 30, [140, 40, 70]) // something red touching the edge of the photo
  paint(20, 10, 100, 95, [225, 212, 190]) // the sweater, lit a little darker than its yarn colour
  paint(56, 14, 62, 18, [140, 40, 70]) // a small neck tag
  paint(40, 50, 80, 66, [135, 38, 66]) // the motif
  const { box, mask, size } = motifMask(data, w, h, '#8f2c48', '#efe1cb')
  assert.deepEqual(box, { x0: 40, x1: 79, y0: 50, y1: 65 })
  assert.equal(mask.reduce((a, b) => a + b, 0), 40 * 16)
  assert.equal(size, 44)
})

test('a photo with the two yarn colours swapped is repainted: the bigger part becomes the body colour', async () => {
  const { recolourPixels } = await import('../src/lib/photoColours.js')
  const w = 200
  const h = 160
  const data = new Uint8ClampedArray(w * h * 4)
  const paint = (x0, y0, x1, y1, [r, g, b]) => {
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) data.set([r, g, b, 255], (y * w + x) * 4)
  }
  paint(0, 0, w, h, [140, 125, 110]) // studio background
  paint(40, 20, 160, 140, [70, 110, 70]) // the body came out green...
  paint(80, 40, 120, 60, [220, 150, 170]) // ...and the motif pink
  assert.equal(recolourPixels(data, w, h, ['#3c7841', '#e696af']), true)
  const at = (x, y) => [...data.slice((y * w + x) * 4, (y * w + x) * 4 + 3)]
  const body = at(100, 110)
  const motif = at(100, 50)
  assert.ok(body[0] > body[1], `body should be pink now, got ${body}`)
  assert.ok(motif[1] > motif[0], `motif should be green now, got ${motif}`)
  assert.deepEqual(at(5, 5), [140, 125, 110]) // background untouched
})

test('an outline drawing is filled into a solid shape, a solid one is left alone', async () => {
  const { fillHoles, inkShareInBox, traceMask } = await import('../src/lib/pictureMotif.js')
  const size = 40
  const ring = new Uint8Array(size * size)
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const d = Math.hypot(x - 20, y - 20)
    if (d <= 15 && d >= 12) ring[y * size + x] = 1
  }
  assert.ok(inkShareInBox(ring, size) < 0.35)
  const filled = fillHoles(ring, size)
  assert.equal(filled[20 * size + 20], 1) // the middle is filled
  assert.equal(filled[0], 0) // the outside stays empty
  const rows = traceMask(filled, size, 9, 9)
  assert.equal(rows[Math.floor(rows.length / 2)][4], '#')
})
