// A row of buttons where one is selected. Options the level doesn't allow are simply not shown.
export default function Choice({ label, options, value, onPick, format = String }) {
  return (
    <div className="choice">
      <h3>{label}</h3>
      <div className="wrap" role="group" aria-label={label}>
        {options.map((option) => (
          <button key={String(option)} aria-pressed={option === value} onClick={() => onPick(option)}>
            {format(option)}
          </button>
        ))}
      </div>
    </div>
  )
}
