import { useState } from 'react'
import NumberField from './NumberField.jsx'
import { calculate } from '../api.js'

function Tool({ title, fields, run, render }) {
  const [values, setValues] = useState(Object.fromEntries(fields.map((f) => [f.key, f.start])))
  const [answer, setAnswer] = useState(null)
  const [error, setError] = useState('')
  async function go() {
    setError('')
    try { setAnswer(await run(values)) } catch (e) { setAnswer(null); setError(e.message) }
  }
  return (
    <div className="tool">
      <h2>{title}</h2>
      <div className="fields">
        {fields.map((f) => (
          <NumberField key={f.key} label={f.label} value={values[f.key]} min={f.min} max={f.max} step={f.step ?? 0.5}
            onCommit={(v) => setValues({ ...values, [f.key]: v })} />
        ))}
      </div>
      <button className="dark" onClick={go}>Work it out</button>
      {error && <p className="error" role="alert">{error}</p>}
      {answer && <div className="answer" aria-live="polite">{render(answer)}</div>}
    </div>
  )
}

export default function ToolsPage({ onUseGauge }) {
  return (
    <section className="tools">
      <h1>Knitting tools</h1>
      <Tool title="Gauge from a swatch"
        fields={[
          { key: 'stitches', label: 'Stitches counted', start: 20, min: 1, max: 200, step: 1 },
          { key: 'width_cm', label: 'Across (cm)', start: 9, min: 0.5, max: 50 },
          { key: 'rows', label: 'Rows counted', start: 28, min: 1, max: 200, step: 1 },
          { key: 'height_cm', label: 'Down (cm)', start: 9.5, min: 0.5, max: 50 },
        ]}
        run={(v) => calculate('gauge-from-swatch', v)}
        render={(a) => (
          <>
            <p><b>{a.sts_per_10cm}</b> stitches and <b>{a.rows_per_10cm}</b> rounds per 10 cm</p>
            <button onClick={() => onUseGauge({ sts: a.sts_per_10cm, rows: a.rows_per_10cm })}>Use this gauge in my design →</button>
          </>
        )} />
      <Tool title="Gauge converter"
        fields={[
          { key: 'count', label: 'Pattern stitch count', start: 100, min: 1, max: 2000, step: 1 },
          { key: 'pattern_sts_per_10cm', label: 'Pattern gauge (sts / 10 cm)', start: 20, min: 1, max: 60 },
          { key: 'your_sts_per_10cm', label: 'Your gauge (sts / 10 cm)', start: 22, min: 1, max: 60 },
        ]}
        run={(v) => calculate('gauge-converter', v)}
        render={(a) => <p>That piece is <b>{a.width_cm} cm</b> wide. Cast on <b>{a.your_count}</b> ({a.even_count} for an even number).</p>} />
      <Tool title="Increase or decrease evenly"
        fields={[
          { key: 'current', label: 'Stitches now', start: 100, min: 2, max: 2000, step: 1 },
          { key: 'change', label: 'Change (minus to decrease)', start: 12, min: -1000, max: 1000, step: 1 },
        ]}
        run={(v) => calculate('spread-evenly', v)}
        render={(a) => <p><b>{a.instructions}</b>. You'll have {a.result} stitches.</p>} />
    </section>
  )
}
