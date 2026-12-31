import { useEffect, useRef } from 'react'
import type { Picture } from './pictures'

type Props = { pictures: Picture[]; at: number; onMove: (at: number) => void; onClose: () => void }

export function Lightbox({ pictures, at, onMove, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const { large, text } = pictures[at]
  const step = (by: number) => onMove((at + by + pictures.length) % pictures.length)

  useEffect(() => {
    dialog.current!.showModal()
  }, [])

  return (
    <dialog
      ref={dialog} className="lightbox" aria-label={text} onClose={onClose}
      onClick={(e) => e.target === e.currentTarget && dialog.current!.close()}
      onKeyDown={(e) => { if (e.key === 'ArrowLeft') step(-1); if (e.key === 'ArrowRight') step(1) }}
    >
      <figure>
        <img src={large} width={1600} height={900} alt={text} />
        <figcaption>{text}</figcaption>
      </figure>
      <div className="lightbox-buttons">
        <button type="button" onClick={() => step(-1)}>Previous</button>
        <button type="button" onClick={() => step(1)}>Next</button>
        <button type="button" onClick={() => dialog.current!.close()}>Close</button>
      </div>
    </dialog>
  )
}
