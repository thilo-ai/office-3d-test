import { useState } from 'react'
import { carpet, oak } from './pictures'

/** The same view twice, one over the other. The handle moves the border between them. */
export function Compare() {
  const [at, setAt] = useState(50)
  return (
    <div className="compare" style={{ '--at': `${at}%` } as React.CSSProperties}>
      <img src={oak.large} srcSet={`${oak.small} 800w, ${oak.large} 1600w`} sizes="(max-width: 1300px) 94vw, 1240px" width={1600} height={900} alt={oak.text} loading="lazy" />
      <img className="compare-top" src={carpet.large} srcSet={`${carpet.small} 800w, ${carpet.large} 1600w`} sizes="(max-width: 1300px) 94vw, 1240px" width={1600} height={900} alt={carpet.text} loading="lazy" />
      <span className="compare-line" aria-hidden="true"><svg viewBox="0 0 20 20"><path d="M7 5l-5 5 5 5M13 5l5 5-5 5" /></svg></span>
      <input type="range" min={0} max={100} value={at} onChange={(e) => setAt(Number(e.target.value))} aria-label="How much of the picture shows the carpet" />
      <span className="compare-name">Carpet</span>
      <span className="compare-name is-right">Oak</span>
    </div>
  )
}
