import { useRef, useState } from 'react'
import pdf from '../../drawings/office.pdf?url'
import { Compare } from './Compare'
import { Lightbox } from './Lightbox'
import { Model } from './Model'
import { office, type RoomKey } from './model/office'
import { above, rooms, type Picture } from './pictures'
import plan from './pictures/plan.png'
import { Plan } from './Plan'
import { Walk } from './Walk'

const all = [above, ...rooms.flatMap((r) => r.pictures)]

export function App() {
  const [room, setRoom] = useState<RoomKey>('whole')
  const [open, setOpen] = useState<number | null>(null)
  const top = useRef<HTMLElement>(null)

  const show = (key: RoomKey) => {
    setRoom(key)
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches
    top.current!.scrollIntoView({ behavior: still ? 'auto' : 'smooth' })
  }
  const image = (p: Picture, sizes: string) => (
    <button key={p.small} type="button" className="picture" onClick={() => setOpen(all.indexOf(p))}>
      <img src={p.large} srcSet={`${p.small} 800w, ${p.large} 1600w`} sizes={sizes} width={1600} height={900} alt={p.text} loading="lazy" />
    </button>
  )

  return (
    <>
      <main>
        <header ref={top} className="hero">
          <div className="hero-text">
            <h1>An apartment becomes our office</h1>
            <p>Built in 3D from a measured plan. Turn it with your mouse or your finger, or pick a room.</p>
          </div>
          <Model room={room} />
          <nav className="rooms" aria-label="Rooms in the model">
            <Plan room={room} onPick={setRoom} />
            <ul>
              {office.rooms.map((r) => (
                <li key={r.key}>
                  <button type="button" aria-pressed={r.key === room} onClick={() => setRoom(r.key)}>{r.name}</button>
                </li>
              ))}
            </ul>
          </nav>
        </header>

        <section className="band">
          <div className="wrap">
            <h2>Walk through it</h2>
            <p className="lead">35 seconds at eye level: from the entrance past the kitchen, along the desks and into the meeting room.</p>
          </div>
          <Walk />
        </section>

        <section className="wrap">
          <h2>Room by room</h2>
          <p className="lead">Every picture is calculated from the same model. Open one to see it large.</p>
          {image(above, '(max-width: 1300px) 94vw, 1240px')}
          {rooms.map(({ key, about, pictures }) => {
            const { name, area } = office.rooms.find((r) => r.key === key)!
            return (
              <article key={key} className="room">
                <div className="room-text">
                  <h3>{name}</h3>
                  <p>{about}</p>
                  <p className="room-size">{Math.round(area)} m²</p>
                  <button type="button" className="link" onClick={() => show(key)}>Show it in the model</button>
                </div>
                {pictures.map((p) => image(p, '(max-width: 760px) 94vw, 480px'))}
              </article>
            )
          })}
        </section>

        <section className="wrap">
          <h2>Carpet or oak?</h2>
          <p className="lead">We were not sure, so we looked at both from the same spot. The oak stays.</p>
          <Compare />
        </section>

        <section className="wrap sheet">
          <div>
            <h2>The plan on paper</h2>
            <p className="lead">The whole office with its sizes, and one page for every room with its furniture. It is drawn from the same numbers as the model.</p>
            <a className="download" href={pdf} download="office.pdf">Download the plan (PDF, 0.7 MB)</a>
          </div>
          <a className="sheet-page" href={pdf} aria-label="Open the plan as a PDF"><img src={plan} alt="First page of the plan: the whole office with its sizes" loading="lazy" /></a>
        </section>
      </main>

      <footer className="wrap">
        <p>
          Idea and direction: Igor Jeremić (<a href="https://github.com/ijdigital">@ijdigital</a> on GitHub). Built with <a href="https://thilo-ai.com">Thilo-AI</a>.
        </p>
        <p>
          The code of this site is open source: <a href="https://github.com/thilo-ai/office-3d-test">github.com/thilo-ai/office-3d-test</a>
        </p>
      </footer>
      {open !== null && <Lightbox pictures={all} at={open} onMove={setOpen} onClose={() => setOpen(null)} />}
    </>
  )
}
