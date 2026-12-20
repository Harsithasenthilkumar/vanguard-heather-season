// Draw one band's chart as an image: colour squares, a grid with every fifth line darker,
// stitch numbers along the bottom, round numbers on the right, and a dot where the yarn is caught.

const CELL = 18
const SCALE = 2 // drawn at double size so it stays sharp on high-density screens
const MARGIN = { left: 8, top: 8, right: 34, bottom: 26 }

// Returns the picture and the size to show it at.
export function chartImage(band, colours, repeatsShown = band.repeats > 1 && band.tile_width <= 24 ? 2 : 1) {
  const columns = band.tile_width * repeatsShown
  const rows = band.chart.length
  const canvas = document.createElement('canvas')
  const width = MARGIN.left + columns * CELL + MARGIN.right
  const height = MARGIN.top + rows * CELL + MARGIN.bottom
  canvas.width = width * SCALE
  canvas.height = height * SCALE
  const ctx = canvas.getContext('2d')
  ctx.scale(SCALE, SCALE)
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(0, 0, width, height)
  ctx.translate(MARGIN.left, MARGIN.top)

  const caught = new Set(band.catch_stitches.map(([row, col]) => `${row},${col}`))
  for (let row = 0; row < rows; row++) {
    for (let col = 0; col < columns; col++) {
      const tileCol = col % band.tile_width
      ctx.fillStyle = band.chart[row][tileCol] ? colours[0] : colours[1]
      ctx.fillRect(col * CELL, row * CELL, CELL, CELL)
      if (caught.has(`${row},${tileCol}`)) {
        ctx.fillStyle = band.chart[row][tileCol] ? colours[1] : colours[0]
        ctx.beginPath()
        ctx.arc(col * CELL + CELL / 2, row * CELL + CELL / 2, CELL * 0.18, 0, Math.PI * 2)
        ctx.fill()
      }
    }
  }

  ctx.font = '11px Arial'
  for (let col = 0; col <= columns; col++) {
    ctx.fillStyle = col % 5 ? '#00000022' : '#00000088'
    ctx.fillRect(col * CELL, 0, 1, rows * CELL)
    if (col && col % 5 === 0) ctx.fillText(String(col), col * CELL - 8, rows * CELL + 16)
  }
  for (let row = 0; row <= rows; row++) {
    ctx.fillStyle = row % 5 ? '#00000022' : '#00000088'
    ctx.fillRect(0, row * CELL, columns * CELL, 1)
    if (row && row % 5 === 0) ctx.fillText(String(row), columns * CELL + 6, row * CELL - 2)
  }
  if (repeatsShown > 1) {
    ctx.fillStyle = '#c0392b'
    ctx.fillRect(band.tile_width * CELL, -4, 2, rows * CELL + 8) // where the repeat starts again
  }
  return { src: canvas.toDataURL(), width, height }
}
