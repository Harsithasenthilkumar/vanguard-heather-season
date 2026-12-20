import { finishedSizes } from '../lib/request.js'

export default function MeasurementsTable({ result, request }) {
  return (
    <table className="measure">
      <thead><tr><th>Finished size</th><th>cm</th></tr></thead>
      <tbody>
        {finishedSizes(result, request.gauge).map((row) => (
          <tr key={row.label}><td>{row.label}</td><td>{row.value}</td></tr>
        ))}
      </tbody>
    </table>
  )
}
