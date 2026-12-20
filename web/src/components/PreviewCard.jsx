import { useEffect, useRef, useState } from 'react'
import { drawPreview, previewJpeg } from '../lib/preview.js'
import { bestView, drawDropPreview } from '../lib/dropPreview.js'
import { photoDetails, photoStyle } from '../lib/garment.js'
import { aiPhoto } from '../api.js'

const NECK_NAMES = { crew: 'crew neck', scoop: 'scoop neck', v: 'V-neck', square: 'square neck', boat: 'boat neck', mock: 'mock neck', turtle: 'turtleneck' }

// request must be the request that produced result.
export default function PreviewCard({ result, style, request }) {
  const canvas = useRef(null)
  const [photo, setPhoto] = useState(null)
  const [photoState, setPhotoState] = useState('idle') // idle | working | error
  const [photoError, setPhotoError] = useState('')
  const isDrop = result.garment === 'drop'
  const [view, setView] = useState(bestView(request.placement))

  useEffect(() => setView(bestView(request.placement)), [request.placement])

  useEffect(() => {
    if (isDrop) drawDropPreview(canvas.current, result, request, view)
    else drawPreview(canvas.current, result, { ...style, neck: request.neck ?? style.neck }, request.colours)
    setPhoto(null)
  }, [result, style, request, view, isDrop])

  async function makePhoto() {
    setPhotoState('working')
    try {
      const image = previewJpeg(canvas.current)
      const reply = await aiPhoto(image, photoStyle(request), request.colours, photoDetails(request))
      setPhoto(`data:image/jpeg;base64,${reply.image}`)
      setPhotoState('idle')
    } catch (error) {
      setPhotoError(error.message)
      setPhotoState('error')
    }
  }

  return (
    <article className="preview">
      <div className="top">
        <small>Preview · {isDrop ? `Drop shoulder · ${NECK_NAMES[request.neckline]}` : style.label}</small>
        {isDrop && (
          <div className="toggle small">
            {['front', 'back'].map((v) => <button key={v} aria-pressed={view === v} onClick={() => setView(v)}>{v === 'front' ? 'Front' : 'Back'}</button>)}
          </div>
        )}
      </div>
      <div className={photo ? 'pair' : ''}>
        <canvas ref={canvas} role="img" aria-label={`Knitted preview of the ${isDrop ? 'drop-shoulder' : style.label} sweater`} />
        {photo && (
          <figure>
            <img src={photo} alt="AI photo of the design" />
            <figcaption>AI photo for inspiration. Your exact pattern is the chart.</figcaption>
          </figure>
        )}
      </div>
      <div className="preview-actions">
        <button onClick={makePhoto} disabled={photoState === 'working'}>
          {photoState === 'working' ? 'Making the photo…' : photo ? 'Make another AI photo' : 'See AI photo ↗'}
        </button>
        {photoState === 'error' && <p className="error" role="alert">{photoError}</p>}
      </div>
      <p>{isDrop ? 'Drawn to the real stitch counts: the design sits exactly where the pattern puts it.' : 'Every stitch in the yoke is drawn from your real chart.'}</p>
    </article>
  )
}
