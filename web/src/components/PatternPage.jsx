import ChartCard from './ChartCard.jsx'
import MeasurementsTable from './MeasurementsTable.jsx'
import { chartsOf } from '../lib/garment.js'

// designed = { request, result }: the request that made this result.
export default function PatternPage({ name, style, designed }) {
  if (!designed) return <section><h1>No pattern yet</h1><p>Make a design first.</p></section>
  const { request, result } = designed
  const isDrop = result.garment === 'drop'
  const chartSection = isDrop ? 'Add your design' : 'Yoke'
  const what = isDrop ? `Drop-shoulder sweater, ${request.neckline === 'v' ? 'V' : request.neckline} neck` : style.label
  return (
    <section className="pattern">
      <button onClick={() => window.print()}>Print / Save PDF</button>
      <h1>{name}</h1>
      <p>{what} · {request.gauge.sts} stitches and {request.gauge.rows} {isDrop ? 'rows' : 'rounds'} per 10 cm · {request.level} level.
        A generated pattern from your measurements: knit a swatch and check the fit as you go.</p>
      <MeasurementsTable result={result} request={request} />
      {result.warnings.map((w) => <p key={w} className="warning">{w}</p>)}
      {result.instructions.map((section) => (
        <div key={section.section}>
          <h2>{section.section}</h2>
          {section.steps.map((step, i) => <label key={i}><input type="checkbox" />{step}</label>)}
          {section.section === chartSection && (
            <div className="chart">{chartsOf(result).map((c, i) => <ChartCard key={i} chart={c} colours={request.colours} />)}</div>
          )}
        </div>
      ))}
    </section>
  )
}
