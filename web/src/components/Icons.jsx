// Small line drawings for the customise steps. They use currentColor, so they follow the theme.

const BODY = 'M14 58 L10 29 Q10 20 22 17 L31 14 L49 14 L58 17 Q70 20 70 29 L66 58 Z'

function Sweater({ children, neck }) {
  return (
    <svg viewBox="0 0 80 62" className="icon-svg" aria-hidden="true">
      <path d={BODY} className="knit" />
      {neck}
      {children}
    </svg>
  )
}

const NECKS = {
  crew: <path d="M31 14 Q40 24 49 14" className="cut" />,
  rib: <path d="M31 14 Q40 24 49 14" className="cut" />,
  scoop: <path d="M27 15 Q40 33 53 15" className="cut" />,
  v: <path d="M31 14 L40 31 L49 14" className="cut" />,
  square: <path d="M29 14 L29 27 L51 27 L51 14" className="cut" />,
  boat: <path d="M22 16 Q40 20 58 16" className="cut thin" />,
  mock: <><rect x="31" y="5" width="18" height="10" rx="2" className="knit" /><path d="M33 8 V14 M37 8 V14 M41 8 V14 M45 8 V14" className="rib" /></>,
  turtle: <><rect x="30" y="1" width="20" height="14" rx="2" className="knit" /><path d="M30 8 H50" className="line" /><path d="M33 9 V14 M37 9 V14 M41 9 V14 M45 9 V14" className="rib" /></>,
  rolled: <><path d="M31 14 Q40 23 49 14" className="cut" /><path d="M29 13 Q40 9 51 13" className="roll" /></>,
}

export function NeckIcon({ kind }) {
  return <Sweater neck={NECKS[kind]} />
}

export function WearerIcon({ kind }) {
  if (kind === 'women') {
    return (
      <svg viewBox="0 0 80 62" className="icon-svg" aria-hidden="true">
        <path d="M18 58 Q22 40 14 29 Q12 20 24 17 L32 14 L48 14 L56 17 Q68 20 66 29 Q58 40 62 58 Z" className="knit" />
        <path d="M32 14 Q40 23 48 14" className="cut" />
      </svg>
    )
  }
  if (kind === 'men') return <Sweater neck={NECKS.crew}><path d="M14 52 H66" className="line" /></Sweater>
  return (
    <svg viewBox="0 0 80 62" className="icon-svg" aria-hidden="true">
      <path d="M24 56 L21 34 Q21 27 30 25 L35 23 L45 23 L50 25 Q59 27 59 34 L56 56 Z" className="knit" />
      <path d="M35 23 Q40 30 45 23" className="cut" />
      <path d="M23 44 H57" className="line" />
    </svg>
  )
}

export function GarmentIcon({ kind }) {
  if (kind === 'yoke') {
    return (
      <Sweater neck={NECKS.crew}>
        <path d="M20 22 Q40 40 60 22" className="line" />
        <path d="M24 26 L27 23 L30 26 L33 23 L36 26 L39 23 L42 26 L45 23 L48 26 L51 23 L54 26" className="motif" />
      </Sweater>
    )
  }
  return (
    <svg viewBox="0 0 80 62" className="icon-svg" aria-hidden="true">
      <path d="M22 58 V16 L31 14 L49 14 L58 16 V58 Z M22 16 L6 44 L14 48 L22 34 M58 16 L74 44 L66 48 L58 34" className="knit" />
      <path d="M31 14 Q40 23 49 14" className="cut" />
      <path d="M36 32 L40 28 L44 32 L40 36 Z" className="motif-fill" />
    </svg>
  )
}

const FIGURE = (
  <>
    <circle cx="30" cy="9" r="6" className="line" />
    <path d="M20 20 Q30 16 40 20 L44 46 L42 68 L18 68 L16 46 Z" className="line" />
    <path d="M20 20 L12 46 L10 66 M40 20 L48 46 L50 66" className="line" />
  </>
)

const MEASURES = {
  chest_cm: <path d="M15 32 H45" className="measure" />,
  length_cm: <path d="M24 19 V68" className="measure" />,
  cross_back_cm: <path d="M19 20 H41" className="measure" />,
  upper_arm_cm: <ellipse cx="45" cy="32" rx="4" ry="2" className="measure" />,
  armhole_cm: <path d="M41 20 V33" className="measure" />,
  arm_length_cm: <path d="M40 20 L48 46 L50 66" className="measure" />,
  wrist_cm: <ellipse cx="50" cy="64" rx="3.5" ry="1.6" className="measure" />,
}

export function MeasureIcon({ kind }) {
  return (
    <svg viewBox="0 0 60 72" className="measure-svg" aria-hidden="true">
      {FIGURE}
      {MEASURES[kind]}
    </svg>
  )
}
