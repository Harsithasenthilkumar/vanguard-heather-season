import { useMemo } from 'react'
import { chartImage } from '../lib/chart.js'

// chart comes from chartsOf(result): { band, title, detail }.
export default function ChartCard({ chart, colours }) {
  const { band, title, detail } = chart
  const image = useMemo(() => chartImage(band, colours), [band, colours])
  return (
    <div className="chart-card">
      <div className="line">
        <h3>{title}</h3>
        <span>{detail}</span>
      </div>
      <div className="chart-scroll"><img src={image.src} width={image.width} height={image.height} alt={`${title}: ${detail}`} /></div>
      <div className="legend">
        <span><i style={{ background: colours[0] }} /> Pattern colour</span>
        <span><i style={{ background: colours[1] }} /> Background colour</span>
        {band.catch_stitches.length > 0 && <span><b>•</b> Catch the carried yarn here</span>}
        {band.repeats > 1 && <span><b className="repeat-mark">|</b> Repeat starts again</span>}
      </div>
    </div>
  )
}
