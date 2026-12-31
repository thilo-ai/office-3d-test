import { office, type RoomKey } from './model/office'

const [whole, ...parts] = office.rooms
const [w, e, n, s] = whole.box

/** The plan, drawn from the same numbers as the model. A click on a room shows it. The buttons next to it do the same. */
export function Plan({ room, onPick }: { room: RoomKey; onPick: (key: RoomKey) => void }) {
  return (
    <svg className="plan" viewBox={`${w - 0.1} ${n - 0.1} ${e - w + 0.2} ${s - n + 0.2}`} aria-hidden="true">
      <rect className="plan-floor" x={w} y={n} width={e - w} height={s - n} onClick={() => onPick('whole')} />
      {parts.map(({ key, box }) => (
        <rect
          key={key}
          className={key === room ? 'plan-room is-shown' : 'plan-room'}
          x={box[0]} y={box[2]} width={box[1] - box[0]} height={box[3] - box[2]}
          onClick={() => onPick(key)}
        />
      ))}
      {office.windows.map((b) => <rect key={b.join()} className="plan-window" x={b[0]} y={b[2]} width={b[1] - b[0]} height={b[3] - b[2]} />)}
      {office.walls.map((b) => <rect key={b.join()} className="plan-wall" x={b[0]} y={b[2]} width={b[1] - b[0]} height={b[3] - b[2]} />)}
    </svg>
  )
}
