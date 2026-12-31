import { Link } from 'react-router-dom'
import './scenes.css'

/* Original warehouse artwork, drawn here so nothing extra is downloaded. All vehicles face right. */

function Carton({ x = 0, y = 0, size = 26, className }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <g className={className}>
        <rect width={size} height={size} rx="2" fill="#d9a55b" />
        <rect y={size * 0.12} width={size} height={size * 0.16} fill="#bd8540" />
        <rect x={size * 0.4} width={size * 0.2} height={size} fill="#f6d59a" />
      </g>
    </g>
  )
}

const Wheel = ({ x, y, r = 11 }) => (
  <g transform={`translate(${x} ${y})`}>
    <g className="wheel">
      <circle r={r} fill="#0b1719" />
      <circle r={r * 0.45} fill="#c6d3d1" />
      <path d={`M${-r * 0.45} 0H${r * 0.45}M0 ${-r * 0.45}V${r * 0.45}`} stroke="#53676a" strokeWidth="1.5" />
    </g>
  </g>
)

export function Truck({ className = '' }) {
  return (
    <svg viewBox="0 0 150 78" className={className} aria-hidden="true">
      <rect x="2" y="6" width="96" height="52" rx="4" fill="#eef4f2" />
      <rect x="10" y="30" width="80" height="6" fill="var(--color-signal)" />
      <path d="M102 20h26l18 22v16h-44z" fill="var(--color-signal)" />
      <path d="M108 26h17l12 15h-29z" fill="#cfeef7" />
      <rect x="2" y="56" width="144" height="6" fill="#53676a" />
      <Wheel x={26} y={64} /><Wheel x={52} y={64} /><Wheel x={124} y={64} />
    </svg>
  )
}

export function Forklift({ className = '', load = true }) {
  return (
    <svg viewBox="0 0 110 90" className={className} aria-hidden="true">
      <path d="M22 16h30l8 30h-8l-7-24H28v24h-6z" fill="#c6d3d1" />
      <path d="M8 44h58v30H8z" fill="var(--color-signal)" />
      <path d="M8 44q0-10 12-10h6v10z" fill="var(--color-signal)" />
      <circle cx="37" cy="32" r="7" fill="#e9b98f" />
      <path d="M30 39h14l4 8H28z" fill="#137a4b" />
      <path d="M31 27q6-8 13 0z" fill="#c0392b" />
      <rect x="68" y="8" width="6" height="68" fill="#c6d3d1" />
      <g className="lift">
        <path d="M74 62h34v5H74z" fill="#c6d3d1" />
        {load && <><Carton x={77} y={36} /><Carton x={83} y={12} size={22} /></>}
      </g>
      <Wheel x={22} y={76} r={12} /><Wheel x={56} y={76} r={12} />
    </svg>
  )
}

/** Cartons ride a belt through a barcode scanner; each one comes out with a tick. */
export function Conveyor() {
  const lane = [0, 1, 2, 3]
  return (
    <svg viewBox="0 0 360 250" className="w-full max-w-md overflow-hidden" aria-hidden="true">
      {/* overhead crane lowering a carton */}
      <rect x="0" y="8" width="360" height="8" rx="4" fill="#c6d3d1" opacity="0.35" />
      <g className="crane">
        <rect x="24" y="4" width="34" height="16" rx="4" fill="var(--color-signal)" />
        <g className="hoist">
          <rect x="40" y="-60" width="2" height="100" fill="#c6d3d1" />
          <Carton x={24} y={40} size={34} />
        </g>
      </g>

      {/* what is on the belt before and after the scan */}
      {lane.map((i) => (
        <g key={i} className="ride" style={{ animationDelay: `${i * -1.5}s` }}>
          <Carton y={152} size={38} />
        </g>
      ))}
      <clipPath id="scanned"><rect x="208" y="90" width="152" height="120" /></clipPath>
      <g clipPath="url(#scanned)">
        {lane.map((i) => (
          <g key={i} className="ride" style={{ animationDelay: `${i * -1.5}s` }}>
            <circle cx="19" cy="138" r="10" fill="#2ec27e" />
            <path d="M14 138l4 4 7-8" fill="none" stroke="#fff" strokeWidth="3" />
          </g>
        ))}
      </g>

      {/* scanner arch */}
      <path d="M152 190V104q0-10 10-10h36q10 0 10 10v86h-9v-80h-38v80z" fill="#c6d3d1" />
      <rect x="168" y="100" width="24" height="10" rx="2" fill="var(--color-signal)" />
      <g className="laser"><rect x="162" y="112" width="36" height="3" fill="#ff5a4f" /><rect x="162" y="108" width="36" height="11" fill="#ff5a4f" opacity="0.25" /></g>

      {/* belt */}
      <rect x="-10" y="190" width="380" height="18" rx="9" fill="#0b1719" />
      <path className="belt" d="M-10 199H380" stroke="var(--color-signal)" strokeWidth="4" strokeDasharray="14 14" />
      {[20, 100, 180, 260, 340].map((x) => <Wheel key={x} x={x} y={222} r={13} />)}
    </svg>
  )
}

/** The loading dock on the overview: a truck for what is coming in, one for what is going out. */
export function Dock({ notices = [] }) {
  const count = (to) => notices.find((n) => n.to === to)?.count ?? 0
  const sides = [
    { to: '/purchases', n: count('/purchases'), text: ['order coming in', 'orders coming in', 'Nothing coming in'], truck: 'truck-in left-2' },
    { to: '/sales', n: count('/sales'), text: ['order to send', 'orders to send', 'Nothing to send'], truck: 'truck-out right-2' },
  ]
  return (
    <section className="dock relative mb-4 h-44 overflow-hidden rounded-xl bg-deep text-white shadow-card" aria-label="Loading dock">
      <div className="relative z-10 flex justify-between gap-3 p-4">
        {sides.map((s, i) => (
          <Link key={s.to} to={s.to} className={`flex items-baseline gap-1.5 leading-tight ${i ? 'text-right' : ''}`}>
            {s.n ? <><b className="font-head text-3xl text-signal">{s.n}</b> <span className="text-sm">{s.n === 1 ? s.text[0] : s.text[1]}</span></>
              : <span className="text-sm text-white/70">{s.text[2]}</span>}
          </Link>
        ))}
      </div>
      <div className="floor absolute inset-x-0 bottom-0 h-5" />
      {sides.map((s) => s.n > 0 && <Truck key={s.to} className={`absolute bottom-2 h-12 sm:h-20 ${s.truck}`} />)}
      <div className="shuttle absolute bottom-2"><Forklift className="h-14 sm:h-20" /></div>
    </section>
  )
}

/** Cartons stacking up while something loads. */
export const Loading = ({ label = 'Loading…' }) => (
  <div className="flex items-center gap-3 py-2 text-muted" role="status">
    <span className="stack" aria-hidden="true"><i /><i /><i /></span>{label}
  </div>
)
