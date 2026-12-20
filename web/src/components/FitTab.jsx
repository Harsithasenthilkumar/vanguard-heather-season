import NumberField from './NumberField.jsx'
import { NeckIcon } from './Icons.jsx'
import { applyStyle } from '../lib/request.js'
import { canKnitYoke, chestOf, groupOf, necklinesFor, switchGarment } from '../lib/garment.js'

const YOKE_NECK_LABELS = { rib: 'Crew', mock: 'Mock', turtle: 'Turtle', rolled: 'Rolled' }
const MEASURE_LABELS = {
  length_cm: 'Length', cross_back_cm: 'Shoulder width', upper_arm_cm: 'Upper arm', armhole_cm: 'Armhole depth',
  arm_length_cm: 'Arm length', wrist_cm: 'Wrist',
}

export default function FitTab({ request, options, onReplace }) {
  const group = groupOf(request, options)
  const isDrop = request.garment === 'drop'
  const chest = chestOf(request, options)
  const sizes = options.sizes[group]
  const change = (changes) => onReplace({ ...request, ...changes })
  const toYoke = switchGarment(request, 'yoke', options)

  return (
    <>
      <h3>Sweater</h3>
      <div className="tabs">
        <button aria-pressed={!isDrop} disabled={!toYoke} onClick={() => toYoke && onReplace(toYoke)}
          title={toYoke ? '' : 'Too small for a round yoke'}>Round yoke</button>
        <button aria-pressed={isDrop} onClick={() => onReplace(switchGarment(request, 'drop', options))}>Drop shoulder</button>
      </div>

      {!isDrop && (
        <>
          <h3>Style</h3>
          <div className="wrap">
            {options.styles.filter((s) => s.group === group).map((s) => (
              <button key={s.key} aria-pressed={request.style === s.key} onClick={() => onReplace(applyStyle(request, s))}>{s.label}</button>
            ))}
          </div>
          <h3>Neckline</h3>
          <div className="neck-row">
            {options.yoke_necks.map((key) => {
              const own = options.styles.find((s) => s.key === request.style).neck
              const current = request.neck ?? own
              return (
                <button key={key} aria-pressed={current === key} onClick={() => change({ neck: key === own ? undefined : key })}>
                  <NeckIcon kind={key} />{YOKE_NECK_LABELS[key]}
                </button>
              )
            })}
          </div>
        </>
      )}

      {isDrop && (
        <>
          <h3>Neckline</h3>
          <div className="neck-row">
            {necklinesFor(group, options).map((key) => (
              <button key={key} aria-pressed={request.neckline === key} onClick={() => change({ neckline: key })}>
                <NeckIcon kind={key} />{options.necklines[key].label}
              </button>
            ))}
          </div>
        </>
      )}

      <h3>Size</h3>
      <div className="size-grid compact">
        {sizes.map((s) => {
          const disabled = !isDrop && !canKnitYoke(s.chest_cm, options)
          const selected = isDrop ? request.size === s.key : request.chest_cm === s.chest_cm
          return (
            <button key={s.key} aria-pressed={selected} disabled={disabled}
              onClick={() => (isDrop ? change({ size: s.key, chest_cm: undefined }) : change({ chest_cm: s.chest_cm }))}>
              {s.label}
            </button>
          )
        })}
      </div>
      <div className="fields">
        <NumberField label="Chest (cm)" value={chest} min={isDrop ? 38 : options.yoke_min_chest_cm} max={isDrop ? 165 : 160}
          onCommit={(chest_cm) => change(isDrop ? { chest_cm, size: undefined } : { chest_cm })} />
        <NumberField label="Ease (cm)" value={request.ease_cm} min={0} max={isDrop ? 40 : 30} onCommit={(ease_cm) => change({ ease_cm })} />
      </div>

      {isDrop && (
        <>
          <h3>Your measurements <small>(optional, cm)</small></h3>
          <div className="fields">
            {Object.entries(MEASURE_LABELS).map(([key, label]) => (
              <NumberField key={key} label={label} value={request.measurements?.[key] ?? ''} step={0.5}
                min={options.custom_measurements[key].min} max={options.custom_measurements[key].max}
                onCommit={(v) => change({ measurements: { ...request.measurements, [key]: v } })} />
            ))}
          </div>
          {Object.keys(request.measurements ?? {}).length > 0 && (
            <button className="link" onClick={() => change({ measurements: {} })}>Use the standard measurements again</button>
          )}
        </>
      )}
      <p>Ease is the extra room on top of the body measurement. Sizes are Craft Yarn Council standard body measurements.</p>
    </>
  )
}
