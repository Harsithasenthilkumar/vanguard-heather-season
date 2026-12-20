import { useEffect, useState } from 'react'
import { aiMotif, aiPhoto, getQuiz, makeDesign, buildQuiz, motifPicture } from '../api.js'
import { aiStyle, photoStyle, pictureSize } from '../lib/garment.js'
import { bestView, drawDropPreview } from '../lib/dropPreview.js'
import { previewJpeg } from '../lib/preview.js'
import { photoToMotif } from '../lib/photoMotif.js'
import { recolourPhoto } from '../lib/photoColours.js'
import { pictureToMotif, svgDataUrl } from '../lib/pictureMotif.js'
import { fillPronouns, pronounsFor, questionSet, quizBody } from '../lib/surprise.js'
import PreviewCard from './PreviewCard.jsx'

function ChartThumb({ rows, colours }) {
  const cell = Math.max(4, Math.floor(Math.min(200 / rows[0].length, 150 / rows.length))) // fit a 200 x 150 box
  return (
    <svg width={rows[0].length * cell} height={rows.length * cell} role="img" aria-label="The motif as a stitch chart">
      {rows.flatMap((row, y) => [...row].map((ch, x) => (
        <rect key={`${x}-${y}`} x={x * cell} y={y * cell} width={cell - 0.5} height={cell - 0.5} fill={ch === '#' ? colours[0] : colours[1]} />
      )))}
    </svg>
  )
}

// When the AI drawing fails, use our hand-drawn library motif (always clean) rather than the AI text motif,
// whose small grids often look blobby.
const USE_TEXT_MOTIF = false

const OBSESSION_LABELS = { sports: '⚽ Sports', pet: '🐾 Their pet', music: '🎵 Music', movies: '🎬 Movies & shows', anime: '🌸 Anime', gaming: '🎮 Gaming' }
const FIELD_LABELS = { sport: 'Which sport?', number: 'A lucky or jersey number?', kind: 'What kind?', breed: 'Breed?', colour: 'Fur colour?', name: 'Name?', vibe: 'What vibe?' }
const NOTE_EXAMPLES = ['make it snowy', 'something with mountains', 'keep it simple and calm', 'a little moon']
const START = { forWhom: null, name: '', fit: null, set: null, skill: null, answers: {}, picked: [], details: {}, note: '', size: null, build: 'athletic' }

function Choice({ options, value, onPick }) {
  return (
    <div className="answers">
      {options.map(([key, label]) => <button key={key} aria-pressed={value === key} onClick={() => onPick(key)}>{label}</button>)}
    </div>
  )
}

export default function SurprisePage({ options, onOpenStudio, onOpenPattern, onShare }) {
  const [quiz, setQuiz] = useState(null)
  const [state, setState] = useState(START)
  const [step, setStep] = useState(0)
  const [outcome, setOutcome] = useState(null) // { out, request, result, aiName }
  const [working, setWorking] = useState('')
  const [error, setError] = useState('')
  const [seed, setSeed] = useState(1)

  useEffect(() => { getQuiz().then(setQuiz).catch((e) => setError(e.message)) }, [])
  if (!quiz) return <section className="quiz"><p>{error || 'Loading the quiz…'}</p></section>

  const set = (changes) => setState({ ...state, ...changes })
  const qset = state.fit ? questionSet(state) : null
  const questions = qset ? quiz.sets[qset] : []
  const words = state.forWhom && state.fit ? pronounsFor(quiz, state.forWhom, state.fit) : quiz.pronouns.unisex
  const fill = (text) => fillPronouns(text, words)
  const total = 7 + questions.length
  const go = (n = step + 1) => setStep(n)

  // A flat sweater: the AI photo designs the motif on a plain sketch, and we trace that motif into the chart,
  // so the photo and the pattern match. Returns null when it can't be used.
  async function motifFromPhoto(request, subject) {
    if (request.garment !== 'drop') return null
    try {
      const plain = await makeDesign(request)
      const view = bestView(request.placement)
      const sketch = document.createElement('canvas')
      drawDropPreview(sketch, { ...plain, places: [] }, request, view)
      const size = pictureSize(request)
      const reply = await aiPhoto(previewJpeg(sketch), photoStyle(request), request.colours, {
        motif: subject, placement: request.placement, view, design_motif: true, neck: request.neckline,
        motif_share: Math.min(1, size.cols / plain.counts.cast_on),
      })
      const photo = await recolourPhoto(`data:image/jpeg;base64,${reply.image}`, request.colours) // exact yarn colours
      const { rows, closeUp } = await photoToMotif(photo, request.colours, size.cols, size.rows,
        (r) => makeDesign({ ...request, motif: { picture: r } }))
      return { rows, closeUp, photo }
    } catch (photoError) {
      console.warn('Motif from the AI photo could not be used:', photoError?.message)
      return null
    }
  }

  // Try the AI photo's motif first (flat sweaters), then an AI drawing, then the AI text motif, then the
  // engine's own motif. Each is checked by the engine.
  async function reveal(nextSeed) {
    setWorking('Knitting your sweater…')
    setError('')
    try {
      const out = await buildQuiz(quizBody(state, nextSeed))
      let request = out.request
      let aiName = null
      let picture = null
      let photo = null
      if (out.picture_subject) {
        setWorking(`The AI is designing ${out.picture_subject} for your sweater…`)
        const fromPhoto = await motifFromPhoto(request, out.picture_subject)
        if (fromPhoto) {
          request = { ...request, motif: { picture: fromPhoto.rows }, motif_label: out.picture_subject }
          picture = fromPhoto.closeUp
          photo = fromPhoto.photo
        }
      }
      if (out.picture_subject && !picture) {
        setWorking(`The AI is drawing ${out.picture_subject}…`)
        try {
          // One object draws better than "headphones or music notes", and a second drawing gets another chance.
          const subject = out.picture_subject.split(/ or |, /)[0]
          const size = pictureSize(request)
          const base = request
          let rows = null
          let image = null
          let lastError = null
          for (let attempt = 0; attempt < 2 && !rows; attempt++) {
            try {
              const { svg } = await motifPicture(subject)
              image = svgDataUrl(svg)
              rows = await pictureToMotif(image, size.cols, size.rows, (r) => makeDesign({ ...base, motif: { picture: r } }))
            } catch (attemptError) {
              lastError = attemptError
              console.warn(`AI drawing try ${attempt + 1} could not be used:`, attemptError?.message)
            }
          }
          if (!rows) throw lastError ?? new Error('The AI drawing could not be used.')
          request = { ...request, motif: { picture: rows }, motif_label: subject }
          picture = image
        } catch (pictureError) {
          console.warn('AI drawing could not be used:', pictureError?.message)
          picture = null // fall through to the next option
        }
      }
      if (USE_TEXT_MOTIF && !picture && out.ai_answers) {
        setWorking('The AI is drawing the motif…')
        try {
          const ai = await aiMotif(out.ai_answers, request.level, aiStyle(request))
          request = { ...request, motif: { ai: ai.rows } }
          aiName = ai.name
        } catch {
          aiName = null // keep the engine's own motif
        }
      }
      const result = await makeDesign(request)
      setOutcome({ out, request, result, aiName, picture, photo, stamp: Date.now(), missed: Boolean(out.picture_subject && !picture) })
      setSeed(nextSeed)
    } catch (e) {
      setError(e.message)
    } finally {
      setWorking('')
    }
  }

  if (working) return <section className="quiz reveal"><div className="snow-spinner" aria-hidden="true">❄</div><h1>{working}</h1></section>

  if (outcome) {
    const { out, request, result, aiName, picture, photo, stamp, missed } = outcome
    const p = out.personality
    const style = options.styles.find((s) => s.key === request.style)
    return (
      <section className="result">
        <div className="result-head">
          <small>{state.forWhom === 'me' ? 'YOUR' : `${(state.name || 'THEIR').toUpperCase()}'S`} SWEATER PERSONALITY</small>
          <h1>{p.name}</h1>
          <div className="blend">
            {p.blend.map((b) => <span key={b.trait}><i style={{ width: `${b.percent * 2}px` }} />{b.label} {b.percent}%</span>)}
          </div>
          <blockquote>“{p.quote}”</blockquote>
        </div>
        <div className="result-body">
          <PreviewCard key={stamp} result={result} style={style} request={request} initialPhoto={photo} />
          <div>
            <h2>The palette</h2>
            <div className="palette">
              {p.palette.map((c) => <div key={c.hex}><i style={{ background: c.hex }} /><span>{c.meaning}</span></div>)}
            </div>
            <h2>Why this design</h2>
            <ul className="because">
              {p.why.map((line, i) => [line, i]).filter(([line, i]) => !(picture && i > p.motif_line && line.includes('AI designer'))).map(([line, i]) => (
                <li key={line}>{picture && i === p.motif_line ? (photo ? `The AI photo designed ${out.picture_subject}, and we turned that exact motif into stitches the engine checked can be knitted.` : `Our AI designer drew ${out.picture_subject}, and the engine turned it into stitches it checked can be knitted.`) : line}</li>
              ))}
            </ul>
            {aiName && <p>The AI named its motif <b>{aiName}</b>.</p>}
            {missed && (
              <p className="warning">
                The AI drawing of {out.picture_subject} didn't come out knittable this time, so {aiName ? 'the AI drew a simpler motif instead' : 'we used one of our motifs'}.{' '}
                <button className="link" onClick={() => reveal(seed)}>Try the AI drawing again</button>
              </p>
            )}
            {picture && (
              <div className="ai-to-chart">
                <figure><img src={picture} alt={`The AI's drawing of ${out.picture_subject}`} /><figcaption>{photo ? 'The motif in the AI photo' : `The AI drew ${out.picture_subject}`}</figcaption></figure>
                <span aria-hidden="true">→</span>
                <figure><ChartThumb rows={result.main_motif} colours={request.colours} /><figcaption>We turned it into stitches</figcaption></figure>
              </div>
            )}
            <div className="wrap">
              <button className="dark" onClick={() => reveal(seed + 1)}>🎲 Show me another</button>
              <button className="dark" onClick={() => onOpenStudio(request, result)}>Make it yours →</button>
              <button onClick={() => onOpenPattern(request, result)}>Get the pattern</button>
              {state.forWhom === 'friend' && <button onClick={() => onShare(request)}>🎁 Gift it (copy link)</button>}
              <button onClick={() => { setOutcome(null); setStep(0); setState(START) }}>Start again</button>
            </div>
          </div>
        </div>
      </section>
    )
  }

  let screen
  if (step === 0) {
    screen = (
      <>
        <h1>Design a sweater that feels like them 🧶</h1>
        <p className="lead">Answer a few quick questions about how they live, not what they wear. We'll knit their personality into a one-of-a-kind sweater. No right or wrong answers, just go with your gut.</p>
        <button className="dark" onClick={() => go()}>Start</button>
      </>
    )
  } else if (step === 1) {
    screen = (
      <>
        <h1>Who's this sweater for?</h1>
        <Choice options={[['me', '🙋 Me'], ['friend', '🎁 A friend']]} value={state.forWhom} onPick={(forWhom) => { set({ forWhom }); if (forWhom === 'me') go() }} />
        {state.forWhom === 'friend' && (
          <div className="line">
            <input aria-label="Their name (optional)" placeholder="What's their name? (optional)" maxLength={16} value={state.name} onChange={(e) => set({ name: e.target.value })} />
            <button className="dark" onClick={() => go()}>Next →</button>
          </div>
        )}
      </>
    )
  } else if (step === 2) {
    screen = (
      <>
        <h1>Which fit should we design?</h1>
        <Choice options={[['women', "Women's"], ['men', "Men's"], ['unisex', 'Unisex']]} value={state.fit}
          onPick={(fit) => { set({ fit, set: fit === 'unisex' ? state.set : fit, size: null, answers: {} }); if (fit !== 'unisex') go() }} />
        {state.fit === 'unisex' && (
          <>
            <h3>Which set of questions feels closer to them?</h3>
            <Choice options={[['women', 'The first set (nails, bag, shoes…)'], ['men', 'The second set (grooming, pockets, wrist…)']]} value={state.set} onPick={(s) => { set({ set: s, answers: {} }); go() }} />
          </>
        )}
      </>
    )
  } else if (step === 3) {
    screen = (
      <>
        <h1>{quiz.skill.title}</h1>
        <Choice options={Object.entries(quiz.skill.options)} value={state.skill} onPick={(skill) => { set({ skill }); go() }} />
      </>
    )
  } else if (step < 4 + questions.length) {
    const q = questions[step - 4]
    screen = (
      <>
        <p className="instruction">{fill('Pick the one that sounds most like {them}.')}</p>
        <h1>{fill(q.title)}</h1>
        <Choice options={q.options.map((label, i) => [i, label])} value={state.answers[q.id]}
          onPick={(i) => { set({ answers: { ...state.answers, [q.id]: i } }); go() }} />
      </>
    )
  } else if (step === 4 + questions.length) {
    screen = (
      <>
        <h1>{fill("What's {their} obsession?")}</h1>
        <p className="instruction">Pick any that fit, or skip.</p>
        <div className="chips">
          {Object.keys(quiz.obsessions).map((key) => (
            <button key={key} aria-pressed={state.picked.includes(key)}
              onClick={() => set({ picked: state.picked.includes(key) ? state.picked.filter((k) => k !== key) : [...state.picked, key] })}>
              {OBSESSION_LABELS[key]}
            </button>
          ))}
        </div>
        {state.picked.map((key) => (
          <div key={key} className="follow-up">
            <h3>{OBSESSION_LABELS[key]} <small>(all optional)</small></h3>
            <div className="fields">
              {Object.entries(quiz.obsessions[key]).map(([field, kind]) => (
                <label key={field} className="field">
                  {FIELD_LABELS[field]}
                  {Array.isArray(kind) ? (
                    <select value={state.details[key]?.[field] ?? ''} onChange={(e) => set({ details: { ...state.details, [key]: { ...state.details[key], [field]: e.target.value } } })}>
                      <option value="">Not sure</option>
                      {kind.map((k) => <option key={k} value={k}>{k}</option>)}
                    </select>
                  ) : (
                    <input value={state.details[key]?.[field] ?? ''} maxLength={field === 'number' ? 3 : 20}
                      onChange={(e) => set({ details: { ...state.details, [key]: { ...state.details[key], [field]: e.target.value } } })} />
                  )}
                </label>
              ))}
            </div>
          </div>
        ))}
        <button className="dark" onClick={() => go()}>Next →</button>
      </>
    )
  } else if (step === 5 + questions.length) {
    screen = (
      <>
        <h1>{fill('Anything specific you want on {their} sweater?')}</h1>
        <p className="instruction">Totally optional. A line, a detail, a feeling, anything. Our AI designer turns it into a motif.</p>
        <textarea aria-label="Your note" maxLength={160} rows={3} placeholder={`e.g. "${NOTE_EXAMPLES[seed % NOTE_EXAMPLES.length]}"`} value={state.note} onChange={(e) => set({ note: e.target.value })} />
        <p className="instruction">Please don't add brand logos or characters. We'll make an original version instead.</p>
        <div className="wrap"><button className="dark" onClick={() => go()}>{state.note.trim() ? 'Next →' : 'Skip'}</button></div>
      </>
    )
  } else {
    const isMen = qset === 'men'
    screen = (
      <>
        <h1>{fill('{Their} size')}</h1>
        <div className="size-grid">
          {quiz.sizes[isMen ? 'men' : 'women'].map((s) => <button key={s} aria-pressed={state.size === s} onClick={() => set({ size: s })}>{s}</button>)}
        </div>
        {isMen && (
          <>
            <h3>Build</h3>
            <div className="wrap">{quiz.builds.map((b) => <button key={b} aria-pressed={state.build === b} onClick={() => set({ build: b })}>{b}</button>)}</div>
          </>
        )}
        <button className="dark big" disabled={!state.size} onClick={() => reveal(seed)}>✨ Knit my sweater</button>
      </>
    )
  }

  return (
    <section className="quiz">
      {step > 0 && (
        <div className="progress"><i style={{ width: `${Math.min(100, (step / total) * 100)}%` }} /></div>
      )}
      {screen}
      {error && <p className="error" role="alert">{error}</p>}
      {step > 0 && <button className="link" onClick={() => go(step - 1)}>← Back</button>}
    </section>
  )
}
