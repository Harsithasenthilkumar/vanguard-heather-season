import Swatches from './Swatches.jsx'
import NumberField from './NumberField.jsx'
import { YARNS } from '../lib/request.js'
import { contrastRatio, MIN_CONTRAST } from '../lib/contrast.js'

export default function YarnTab({ request, onChange, onOpenTools }) {
  const [pattern, background] = request.colours
  const yarn = YARNS.find((y) => y.sts === request.gauge.sts && y.rows === request.gauge.rows)
  return (
    <>
      <h3>Pattern colour</h3>
      <Swatches label="Pattern colour" value={pattern} onPick={(c) => onChange({ colours: [c, background] })} />
      <h3>Background colour</h3>
      <Swatches label="Background colour" value={background} onPick={(c) => onChange({ colours: [pattern, c] })} />
      {contrastRatio(pattern, background) < MIN_CONTRAST && (
        <p className="warning">These two colours are close in brightness, so the pattern may be hard to see.</p>
      )}
      <h3>Yarn weight</h3>
      <div className="wrap">
        {YARNS.map((y) => (
          <button key={y.name} aria-pressed={yarn?.name === y.name} onClick={() => onChange({ gauge: { sts: y.sts, rows: y.rows } })}>{y.name}</button>
        ))}
      </div>
      <div className="fields">
        <NumberField label="Stitches / 10 cm" value={request.gauge.sts} min={10} max={40} onCommit={(sts) => onChange({ gauge: { ...request.gauge, sts } })} />
        <NumberField label="Rounds / 10 cm" value={request.gauge.rows} min={10} max={50} onCommit={(rows) => onChange({ gauge: { ...request.gauge, rows } })} />
      </div>
      <p>Knit a swatch and measure it after washing. <button className="link" onClick={onOpenTools}>Work out your gauge from a swatch →</button></p>
    </>
  )
}
