import { useEffect, useState } from 'react'

// A number box that only reports a value once it's a valid number, so half-typed input never reaches the API.
export default function NumberField({ label, value, min, max, step = 0.5, onCommit }) {
  const [text, setText] = useState(String(value))
  useEffect(() => setText(String(value)), [value])
  const commit = () => {
    const number = Number(text)
    if (text !== '' && Number.isFinite(number) && number >= min && number <= max) onCommit(number)
    else setText(String(value))
  }
  return (
    <label className="field">
      {label}
      <input type="number" inputMode="decimal" value={text} min={min} max={max} step={step}
        onChange={(e) => setText(e.target.value)} onBlur={commit} onKeyDown={(e) => e.key === 'Enter' && commit()} />
    </label>
  )
}
