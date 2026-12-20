import { useState } from 'react'
import DesignTab from './DesignTab.jsx'
import YarnTab from './YarnTab.jsx'
import FitTab from './FitTab.jsx'
import PreviewCard from './PreviewCard.jsx'
import ChartCard from './ChartCard.jsx'
import MeasurementsTable from './MeasurementsTable.jsx'
import { chartsOf } from '../lib/garment.js'

const TABS = ['Design', 'Yarn', 'Fit']

// designed = { request, result }: the last request the engine answered, so preview and charts always match.
export default function StudioPage({ request, designed, options, error, onChange, onReplace, onLevel, onOpen, aiInfo, onAiDesign, aiWorking, name, onName }) {
  const [tab, setTab] = useState('Design')
  const isDrop = request.garment === 'drop'
  const style = options.styles.find((s) => s.key === (designed?.request.style ?? request.style))
  const subtitle = isDrop ? `Drop shoulder · knitted flat · design stitched on` : `${style?.label} · round yoke · knitted top down`
  return (
    <div className="studio">
      <div className="stage">
        {designed ? <PreviewCard result={designed.result} style={style} request={designed.request} /> : <article className="preview empty"><p>Making your design…</p></article>}
      </div>
      <div className="charts">
        {designed && chartsOf(designed.result).map((c, i) => <ChartCard key={i} chart={c} colours={designed.request.colours} />)}
      </div>
      <aside>
        <input className="name" aria-label="Design name" maxLength={60} value={name} onChange={(e) => onName(e.target.value)} />
        <p>{subtitle}</p>
        <div className="tabs">{TABS.map((t) => <button key={t} aria-pressed={tab === t} onClick={() => setTab(t)}>{t}</button>)}</div>
        {tab === 'Design' && <DesignTab {...{ request, options, onChange, onLevel, aiInfo, onAiDesign, aiWorking }} />}
        {tab === 'Yarn' && <YarnTab request={request} onChange={onChange} onOpenTools={() => onOpen('Tools')} />}
        {tab === 'Fit' && <FitTab request={request} options={options} onReplace={onReplace} />}
        {error && <p className="error" role="alert">{error}</p>}
        {designed?.result.warnings.map((w) => <p key={w} className="warning">{w}</p>)}
        {designed && <MeasurementsTable result={designed.result} request={designed.request} />}
        {designed && (
          <button className="dark wide" onClick={() => onOpen('Pattern')}>
            View pattern · {isDrop ? `${designed.result.counts?.cast_on ?? ''} stitches across` : `${designed.result.counts.body} stitches round`} →
          </button>
        )}
      </aside>
    </div>
  )
}
