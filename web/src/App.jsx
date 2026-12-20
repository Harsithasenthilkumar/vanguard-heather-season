import { useEffect, useRef, useState } from 'react'
import { aiMotif, getOptions, loadDesign, makeDesign, motifPicture, saveDesign } from './api.js'
import { DEFAULT_REQUEST, fitToLevel, motifKind } from './lib/request.js'
import { aiStyle, pictureSize } from './lib/garment.js'
import { pictureToMotif, svgDataUrl } from './lib/pictureMotif.js'
import HomePage from './components/HomePage.jsx'
import SurprisePage from './components/SurprisePage.jsx'
import CustomisePage from './components/CustomisePage.jsx'
import StudioPage from './components/StudioPage.jsx'
import PatternPage from './components/PatternPage.jsx'
import ToolsPage from './components/ToolsPage.jsx'

const PAGES = ['Surprise me', 'Customise', 'Studio', 'Pattern', 'Tools']
const DESIGN_DELAY_MS = 300

export default function App() {
  const [options, setOptions] = useState(null)
  const [startError, setStartError] = useState('')
  const [page, setPage] = useState('Home')
  const [request, setRequest] = useState(DEFAULT_REQUEST)
  const [designed, setDesigned] = useState(null) // { request, result }
  const [error, setError] = useState('')
  const [name, setName] = useState('My winter sweater')
  const [aiInfo, setAiInfo] = useState(null)
  const [aiWorking, setAiWorking] = useState(false)
  const [status, setStatus] = useState('')
  const latest = useRef(0)

  useEffect(() => {
    getOptions()
      .then(async (loaded) => {
        setOptions(loaded)
        const shared = new URLSearchParams(window.location.search).get('d')
        if (shared) {
          const saved = await loadDesign(shared)
          setRequest({ garment: 'yoke', ...saved.request })
          setPage('Studio')
        }
      })
      .catch((e) => setStartError(e.message))
  }, [])

  useEffect(() => {
    if (!options) return undefined
    const id = ++latest.current
    const asked = request
    const timer = setTimeout(() => {
      makeDesign(asked)
        .then((result) => { if (id === latest.current) { setDesigned({ request: asked, result }); setError('') } })
        .catch((e) => { if (id === latest.current) setError(e.message) })
    }, DESIGN_DELAY_MS)
    return () => clearTimeout(timer)
  }, [request, options])

  if (startError) return <main><h1>Can't reach the design engine</h1><p className="error">{startError}</p></main>
  if (!options) return <main><p>Loading…</p></main>

  const style = options.styles.find((s) => s.key === (designed?.request.style ?? request.style))
  const change = (changes) => setRequest((old) => ({ ...old, ...changes }))
  const changeLevel = (level) => setRequest((old) => {
    if (old.garment !== 'drop') return fitToLevel({ ...old, level }, options.levels[level], options.motifs)
    const custom = motifKind(old.motif) === 'custom' && level !== 'expert'
    return { ...old, level, ...(custom ? { motif: options.motifs[0] } : {}) }
  })
  const adopt = (next, result) => {
    setRequest(next)
    if (result) setDesigned({ request: next, result })
  }

  // The image model draws a picture, we trace it into stitches; the text model is the backup.
  async function drawWithAI(idea) {
    setAiWorking(true)
    setError('')
    try {
      const { svg } = await motifPicture(idea)
      const image = svgDataUrl(svg)
      const size = pictureSize(request)
      const rows = await pictureToMotif(image, size.cols, size.rows, (r) => makeDesign({ ...request, motif: { picture: r } }))
      setAiInfo({ name: idea, why: 'Drawn by the AI, then traced into stitches.', picture: image })
      change({ motif: { picture: rows }, motif_label: idea })
    } catch (pictureError) {
      console.warn('AI drawing could not be used:', pictureError?.message)
      try {
        const reply = await aiMotif({ idea }, request.level, aiStyle(request))
        setAiInfo({ name: reply.name, why: reply.why })
        change({ motif: { ai: reply.rows }, motif_label: idea })
      } catch (e) {
        setError(e.message)
      }
    } finally {
      setAiWorking(false)
    }
  }

  async function share(what = request) {
    try {
      const { id } = await saveDesign(what)
      const link = `${window.location.origin}${window.location.pathname}?d=${id}`
      await navigator.clipboard.writeText(link)
      setStatus('Share link copied')
    } catch (e) {
      setStatus(e.message)
    }
  }

  return (
    <>
      <header>
        <button className="logo" onClick={() => setPage('Home')}><b>Heather Season<i>.</i></b></button>
        <nav>{PAGES.map((p) => <button key={p} aria-pressed={page === p} onClick={() => setPage(p)}>{p}</button>)}</nav>
        <button className="dark" onClick={() => share()}>Share design ↗</button>
      </header>
      <main>
        <div className="line"><small>❄ KNITTABLE WINTER SWEATERS</small><span role="status">{status}</span></div>
        {page === 'Home' && <HomePage onPick={setPage} />}
        {page === 'Surprise me' && (
          <SurprisePage options={options} onShare={share}
            onOpenStudio={(next, result) => { adopt(next, result); setPage('Studio') }}
            onOpenPattern={(next, result) => { adopt(next, result); setPage('Pattern') }} />
        )}
        {page === 'Customise' && <CustomisePage options={options} base={request} onDone={(next) => { setRequest(next); setPage('Studio') }} />}
        {page === 'Studio' && (
          <StudioPage request={request} designed={designed} options={options} error={error}
            onChange={change} onReplace={setRequest} onLevel={changeLevel} onOpen={setPage} aiInfo={aiInfo}
            onAiDesign={drawWithAI} aiWorking={aiWorking} name={name} onName={setName} />
        )}
        {page === 'Pattern' && <PatternPage name={name} style={style} designed={designed} />}
        {page === 'Tools' && <ToolsPage onUseGauge={(gauge) => { change({ gauge }); setPage('Studio') }} />}
      </main>
    </>
  )
}
