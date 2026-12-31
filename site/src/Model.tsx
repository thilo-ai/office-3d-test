import { useEffect, useRef, useState } from 'react'
import { office, type RoomKey } from './model/office'
import type { Viewer } from './model/viewer'
import { above } from './pictures'

const find = (key: RoomKey) => office.rooms.find((r) => r.key === key)!

/** The model to turn. The 3D library and the model are only fetched here, after the page itself is visible. */
export function Model({ room }: { room: RoomKey }) {
  const free = useRef<HTMLDivElement>(null)
  const host = useRef<HTMLDivElement>(null)
  const viewer = useRef<Viewer | null>(null)
  const wanted = useRef(room)
  const [state, setState] = useState<'loading' | 'ready' | 'failed'>('loading')
  const [part, setPart] = useState(0)

  useEffect(() => {
    let alive = true
    const failed = (error: unknown) => {
      console.error(error)
      if (alive) setState('failed')
    }
    import('./model/viewer').then(({ createViewer }) => {
      if (!alive || !host.current) return
      viewer.current = createViewer(host.current, find(wanted.current), {
        still: matchMedia('(prefers-reduced-motion: reduce)').matches,
        free: () => ({ top: free.current?.offsetTop ?? 0, height: free.current?.offsetHeight ?? 1 }),
        onReady: () => alive && setState('ready'),
        onError: failed,
        onProgress: (p) => alive && setPart(p),
      })
    }).catch(failed)
    return () => {
      alive = false
      viewer.current?.dispose()
      viewer.current = null
    }
  }, [])

  useEffect(() => {
    wanted.current = room
    viewer.current?.show(find(room))
  }, [room])

  const keys = (e: React.KeyboardEvent) => {
    const act = { ArrowLeft: () => viewer.current?.turn(-20), ArrowRight: () => viewer.current?.turn(20), '+': () => viewer.current?.zoom(0.8), '-': () => viewer.current?.zoom(1.25) }[e.key]
    if (!act) return
    e.preventDefault()
    act()
  }

  if (state === 'failed') {
    return (
      <div className="model">
        <img className="model-instead" src={above.large} alt={above.text} />
        <p className="model-note">This browser cannot show the 3D model, so here is a picture of it.</p>
      </div>
    )
  }
  return (
    <>
      <div
        ref={host}
        className={state === 'ready' ? 'model-stage is-ready' : 'model-stage'}
        role="img"
        aria-label={`3D model of the office. Shown: ${find(room).name}. The arrow keys turn it, plus and minus zoom.`}
        tabIndex={0}
        onKeyDown={keys}
      />
      <div ref={free} className="model">
      {state === 'loading' && (
        <p className="model-note" role="status">
          Loading the model
          <span className="model-bar"><span style={{ transform: `scaleX(${part})` }} /></span>
        </p>
      )}
      {state === 'ready' && (
        <div className="model-buttons">
          <button type="button" aria-label="Zoom in" onClick={() => viewer.current?.zoom(0.75)}>
            <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 4v12M4 10h12" /></svg>
          </button>
          <button type="button" aria-label="Zoom out" onClick={() => viewer.current?.zoom(1.33)}>
            <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10h12" /></svg>
          </button>
        </div>
      )}
      </div>
    </>
  )
}
