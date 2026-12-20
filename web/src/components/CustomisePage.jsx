import { useState } from 'react'
import { GarmentIcon, MeasureIcon, NeckIcon, WearerIcon } from './Icons.jsx'
import NumberField from './NumberField.jsx'
import { canKnitYoke, makeDrop, makeYoke, necklinesFor } from '../lib/garment.js'

const STEPS = ['Who', 'Garment', 'Size', 'Measurements', 'Neckline']
const WEARERS = [['women', 'Women'], ['men', 'Men'], ['kids', 'Children']]
const YOKE_NECK_LABELS = { rib: 'Crew neck', mock: 'Mock neck', turtle: 'Turtleneck', rolled: 'Rolled neck' }
const HOW_TO = {
  chest_cm: ['Chest', 'Around the fullest part of the chest, tape snug but not tight.'],
  length_cm: ['Garment length', 'From the top of the shoulder, next to the neck, down to where the sweater should end.'],
  cross_back_cm: ['Shoulder width', 'Across the back, from one shoulder bone to the other.'],
  upper_arm_cm: ['Upper arm', 'Around the fullest part of the upper arm.'],
  armhole_cm: ['Armhole depth', 'From the top of the shoulder straight down to the armpit.'],
  arm_length_cm: ['Arm length', 'From the shoulder bone to the wrist bone, arm hanging relaxed.'],
  wrist_cm: ['Wrist', 'Around the wrist bone.'],
}

function Card({ selected, onClick, children, disabled, note }) {
  return (
    <button className="pick-card" aria-pressed={selected} onClick={onClick} disabled={disabled} title={note}>
      {children}
      {disabled && note && <span className="pick-note">{note}</span>}
    </button>
  )
}

export default function CustomisePage({ options, base, onDone }) {
  const [step, setStep] = useState(0)
  const [group, setGroup] = useState(null)
  const [kid, setKid] = useState(null)
  const [garment, setGarment] = useState(null)
  const [size, setSize] = useState(null) // a size key, or 'custom'
  const [custom, setCustom] = useState(false)
  const [chest, setChest] = useState(94)
  const [measures, setMeasures] = useState({})
  const [style, setStyle] = useState(null)
  const [neck, setNeck] = useState(null)

  const sizes = group ? options.sizes[group] : []
  const sizeChest = sizes.find((s) => s.key === size)?.chest_cm
  const usedChest = custom || size === 'custom' ? chest : sizeChest
  const styles = group ? options.styles.filter((s) => s.group === group) : []
  const ready = [
    group && (group !== 'kids' || kid),
    garment,
    size,
    usedChest && (garment === 'drop' || canKnitYoke(usedChest, options)),
    garment === 'drop' ? neck : style && neck,
  ]

  function finish() {
    if (garment === 'drop') {
      const custom_ = custom || size === 'custom'
      onDone(makeDrop({ group, size: custom_ ? null : size, chest: custom_ ? chest : null,
        measurements: custom_ ? measures : {}, neckline: neck, base, options }))
    } else {
      onDone(makeYoke({ style, chest: usedChest, neck, base, options }))
    }
  }

  const next = () => (step === STEPS.length - 1 ? finish() : setStep(step + 1))
  const pronoun = group === 'kids' ? (kid === 'girl' ? 'her' : 'him') : null

  return (
    <section className="wizard">
      <ol className="steps">
        {STEPS.map((name, i) => (
          <li key={name} aria-current={i === step ? 'step' : undefined}>
            <button className="link" disabled={i > step && !ready.slice(0, i).every(Boolean)} onClick={() => setStep(i)}>{i + 1}. {name}</button>
          </li>
        ))}
      </ol>

      {step === 0 && (
        <>
          <h1>Who are you knitting for?</h1>
          <div className="pick-grid">
            {WEARERS.map(([key, label]) => (
              <Card key={key} selected={group === key} onClick={() => { setGroup(key); setSize(null); setStyle(null); setNeck(null) }}>
                <WearerIcon kind={key} />{label}
              </Card>
            ))}
          </div>
          {group === 'kids' && (
            <div className="wrap kid-pick" role="group" aria-label="Boy or girl">
              {['boy', 'girl'].map((k) => <button key={k} aria-pressed={kid === k} onClick={() => setKid(k)}>{k === 'boy' ? 'Boy' : 'Girl'}</button>)}
            </div>
          )}
        </>
      )}

      {step === 1 && (
        <>
          <h1>Which sweater?</h1>
          <div className="pick-grid two">
            {[['yoke', 'Round yoke', 'Colourwork knitted in around the shoulders, in one piece from the top down.'],
              ['drop', 'Drop shoulder', 'Four flat pieces sewn together. More necklines, and the design can go anywhere.']].map(([key, label, text]) => (
              <Card key={key} selected={garment === key} onClick={() => { setGarment(key); setNeck(null) }}>
                <GarmentIcon kind={key} />{label}<span>{text}</span>
              </Card>
            ))}
          </div>
        </>
      )}

      {step === 2 && (
        <>
          <h1>{group === 'kids' ? 'How old?' : 'What size?'}</h1>
          <div className="size-grid">
            {sizes.map((s) => {
              const tooSmall = garment === 'yoke' && !canKnitYoke(s.chest_cm, options)
              return (
                <button key={s.key} aria-pressed={size === s.key} disabled={tooSmall} onClick={() => { setSize(s.key); setCustom(false) }}
                  title={tooSmall ? 'Too small for a round yoke: pick Drop shoulder' : `${s.chest_cm} cm chest`}>
                  {s.label}<small>{s.chest_cm} cm chest</small>
                </button>
              )
            })}
            <button aria-pressed={size === 'custom'} onClick={() => { setSize('custom'); setCustom(true) }}>Custom size<small>your own measurements</small></button>
          </div>
          <p>Standard body sizes from the Craft Yarn Council. {group !== 'kids' && 'There is no standard XXS, so choose Custom size for it.'}
            {garment === 'yoke' && group === 'kids' && ' The two smallest baby sizes are only made as a drop-shoulder sweater.'}</p>
        </>
      )}

      {step === 3 && (
        <>
          <h1>Measurements</h1>
          {size !== 'custom' && (
            <div className="tabs narrow">
              <button aria-pressed={!custom} onClick={() => setCustom(false)}>Standard size {size}</button>
              <button aria-pressed={custom} onClick={() => { setCustom(true); if (sizeChest) setChest(sizeChest) }}>My own measurements</button>
            </div>
          )}
          {!custom && size !== 'custom' ? (
            <p>We'll use the standard measurements for {sizes.find((s) => s.key === size)?.label}. Measure later if you like: you can change them in the Studio.</p>
          ) : (
            <>
              <p>Measure the body, not a sweater. We add the ease (the extra room) for you.
                {garment === 'yoke' ? ' A round yoke only needs the chest: everything else is worked out from it.' : ' Leave a box empty to use the standard size.'}</p>
              <div className="measure-grid">
                {Object.entries(HOW_TO).filter(([key]) => garment === 'drop' || key === 'chest_cm').map(([key, [label, how]]) => (
                  <div key={key} className="measure-card">
                    <MeasureIcon kind={key} />
                    <div>
                      <NumberField label={`${label} (cm)${key === 'chest_cm' ? '' : ' (optional)'}`}
                        value={key === 'chest_cm' ? chest : measures[key] ?? ''} min={key === 'chest_cm' ? 38 : options.custom_measurements[key].min}
                        max={key === 'chest_cm' ? 165 : options.custom_measurements[key].max}
                        onCommit={(v) => (key === 'chest_cm' ? setChest(v) : setMeasures({ ...measures, [key]: v }))} />
                      <small>{how}</small>
                    </div>
                  </div>
                ))}
              </div>
              <p>Waist, hips and height don't change how these sweaters are knitted, so we don't ask for them.</p>
              {garment === 'yoke' && !canKnitYoke(chest, options) && <p className="warning">A round yoke needs at least {options.yoke_min_chest_cm} cm chest. Pick Drop shoulder for smaller sizes.</p>}
            </>
          )}
        </>
      )}

      {step === 4 && garment === 'drop' && (
        <>
          <h1>What neckline would you like?</h1>
          <div className="pick-grid">
            {necklinesFor(group, options).map((key) => (
              <Card key={key} selected={neck === key} onClick={() => setNeck(key)}><NeckIcon kind={key} />{options.necklines[key].label}</Card>
            ))}
          </div>
        </>
      )}

      {step === 4 && garment === 'yoke' && (
        <>
          <h1>Choose the style</h1>
          <div className="gallery">
            {styles.map((s) => (
              <button key={s.key} aria-pressed={style === s.key} onClick={() => { setStyle(s.key); setNeck(s.neck) }}>
                <img src={`/styles/${s.key}.png`} alt="" />{s.label}
              </button>
            ))}
          </div>
          {style && (
            <>
              <h2>Neckline</h2>
              <div className="pick-grid four">
                {options.yoke_necks.map((key) => (
                  <Card key={key} selected={neck === key} onClick={() => setNeck(key)}><NeckIcon kind={key} />{YOKE_NECK_LABELS[key]}</Card>
                ))}
              </div>
              <p>A round yoke grows out from the neck, so these four are the necklines it can really be knitted with.
                V, boat and square necks are on the drop-shoulder sweater.</p>
            </>
          )}
        </>
      )}

      <div className="wizard-nav">
        {step > 0 && <button onClick={() => setStep(step - 1)}>← Back</button>}
        <button className="dark" disabled={!ready[step]} onClick={next}>
          {step === STEPS.length - 1 ? `Design it${pronoun ? ` for ${pronoun}` : ''} →` : 'Next →'}
        </button>
      </div>
    </section>
  )
}
