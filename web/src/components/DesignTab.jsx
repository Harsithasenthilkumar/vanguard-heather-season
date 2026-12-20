import { useState } from 'react'
import Choice from './Choice.jsx'
import { allowedMotifs, cleanPhrase, motifKind, PHRASE_LIMIT } from '../lib/request.js'

const LEVEL_NAMES = { beginner: 'Beginner', intermediate: 'Intermediate', expert: 'Expert' }
const nice = (name) => name.charAt(0).toUpperCase() + name.slice(1)

export default function DesignTab({ request, options, onChange, onLevel, aiInfo, onAiDesign, aiWorking }) {
  const [idea, setIdea] = useState('')
  const isDrop = request.garment === 'drop'
  const rules = options.levels[request.level]
  const motifs = isDrop ? options.motifs : allowedMotifs(rules, options.motifs)
  const phraseAllowed = isDrop || rules.text
  const kind = motifKind(request.motif)
  const phrase = kind === 'phrase' ? request.motif.text : ''
  return (
    <>
      <Choice label="Skill level" options={Object.keys(options.levels)} value={request.level} onPick={onLevel} format={(l) => LEVEL_NAMES[l]} />
      <p>{isDrop
        ? 'The design is embroidered on afterwards in duplicate stitch, so every level can have any motif or phrase.'
        : `Longest float at this level: ${rules.float_limit} stitches. Longer ones get a catch mark on the chart.`}</p>

      <Choice label="Motif" options={motifs} value={kind === 'library' ? request.motif : null} onPick={(motif) => onChange({ motif })} format={nice} />

      {phraseAllowed && (
        <div className="choice">
          <h3>Or knit a phrase</h3>
          <div className="line">
            <input aria-label="Phrase" placeholder="I ♥ MY DOG" value={phrase} maxLength={PHRASE_LIMIT}
              onChange={(e) => { const text = cleanPhrase(e.target.value); onChange({ motif: text.trim() ? { text } : motifs[0] }) }} />
            <span>{phrase.length}/{PHRASE_LIMIT}</span>
          </div>
        </div>
      )}

      <div className="ai-box">
        <h3>Describe it, the AI draws it</h3>
        {(kind === 'ai' || kind === 'picture') && aiInfo && (
          <div className="ai-drawn">
            {aiInfo.picture && <img src={`data:image/png;base64,${aiInfo.picture}`} alt={`The AI's drawing of ${aiInfo.name}`} />}
            <p><b>{aiInfo.name}</b>: {aiInfo.why}</p>
          </div>
        )}
        <div className="line">
          <input aria-label="Motif idea" placeholder="a sleepy fox, a little mountain…" maxLength={40} value={idea} onChange={(e) => setIdea(e.target.value)} />
          <button className="dark" onClick={() => onAiDesign(idea)} disabled={aiWorking || !idea.trim()}>{aiWorking ? 'Drawing…' : 'Draw it ↗'}</button>
        </div>
        <p>Our engine checks the AI's drawing can be knitted before you see it.</p>
      </div>

      {isDrop ? (
        <Choice label="Where does it go?" options={Object.keys(options.placements)} value={request.placement}
          onPick={(placement) => onChange({ placement })} format={(p) => options.placements[p]} />
      ) : (
        <Choice label="Bands" options={rules.bands} value={request.bands} onPick={(bands) => onChange({ bands })} format={(b) => (b === 1 ? '1 band' : '3 bands')} />
      )}
      <Choice label="Motif size" options={isDrop ? ['S', 'M', 'L'] : rules.scales} value={request.scale} onPick={(scale) => onChange({ scale })} format={(s) => ({ S: 'Small', M: 'Medium', L: 'Large' })[s]} />
    </>
  )
}
