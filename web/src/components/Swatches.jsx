export const SHADES = ['#f0dcc3', '#c09276', '#e6a5b5', '#b2a3d9', '#879fc6', '#98af8f', '#aa354d', '#275041', '#222c48', '#242124', '#fffafa']

export default function Swatches({ label, value, onPick }) {
  return (
    <div className="colors" role="group" aria-label={label}>
      {SHADES.map((shade) => (
        <button key={shade} aria-label={`${label} ${shade}`} aria-pressed={shade === value} style={{ background: shade }} onClick={() => onPick(shade)} />
      ))}
      <label className="custom-colour">
        Other
        <input type="color" value={value} onChange={(e) => onPick(e.target.value)} aria-label={`${label}, any colour`} />
      </label>
    </div>
  )
}
