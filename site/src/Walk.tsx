import { useEffect, useRef, useState } from 'react'
import still from './walk/still.jpg'
import large from './walk/walk-1080.mp4'
import small from './walk/walk-540.mp4'

/** The film plays without sound while it can be seen. Nothing of it is fetched before that. */
export function Walk() {
  const video = useRef<HTMLVideoElement>(null)
  const byHand = useRef(false) // stopped by the visitor, so it does not start again by itself
  const [plays, setPlays] = useState(false)
  const [src] = useState(() => (matchMedia('(max-width: 800px)').matches ? small : large))

  useEffect(() => {
    const v = video.current!
    v.muted = true
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const watch = new IntersectionObserver(([seen]) => {
      if (!seen.isIntersecting) v.pause()
      else if (!byHand.current) v.play().catch(() => {}) // a phone that saves power may say no, the button stays
    }, { threshold: 0.35 })
    watch.observe(v)
    return () => watch.disconnect()
  }, [])

  const toggle = () => {
    const v = video.current!
    byHand.current = !v.paused
    if (v.paused) void v.play()
    else v.pause()
  }

  return (
    <figure className="walk">
      <video
        ref={video} src={src} poster={still} width={1920} height={1080} muted loop playsInline preload="none"
        aria-label="A walk through the office at eye level"
        onPlay={() => setPlays(true)} onPause={() => setPlays(false)} onClick={toggle}
      />
      <button type="button" className="walk-button" onClick={toggle}>
        <svg viewBox="0 0 20 20" aria-hidden="true">{plays ? <path d="M7 4v12M13 4v12" /> : <path className="full" d="M6 3.5v13L16.5 10z" />}</svg>
        {plays ? 'Pause' : 'Play'}
      </button>
    </figure>
  )
}
