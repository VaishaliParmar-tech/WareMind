import { qty } from '../components/ui'

/** The warehouse drawn to scale: each location is as wide as its capacity and filled as far as it is used. */
export default function SpaceMap({ locations, used }) {
  const parts = locations.filter((l) => l.is_active && Number(l.capacity) > 0)
  if (!parts.length) return null
  const say = parts.map((l) => `${l.name}: ${qty(used(l.id))} of ${qty(l.capacity)} used`).join('; ')
  return (
    <div role="img" aria-label={say}>
    <div className="flex gap-0.5">
      {parts.map((l) => {
        const share = Math.min(100, (used(l.id) / Number(l.capacity)) * 100)
        return (
          <div key={l.id} className="min-w-6" style={{ flex: `${Number(l.capacity)} 1 0` }} title={`${l.name}: ${qty(used(l.id))} of ${qty(l.capacity)} used`}>
            <div className="h-9 overflow-hidden rounded-sm border border-line/50 bg-paper">
              <div className={`h-full ${share >= 90 ? 'bg-out' : 'bg-heading'}`} style={{ width: `${share}%` }} />
            </div>
          </div>
        )
      })}
    </div>
    {/* names in the same order as the blocks, wrapping so long ones stay readable */}
    <p className="mt-1 flex flex-wrap gap-x-4 text-xs text-muted">
      {parts.map((l) => <span key={l.id} className="break-words">{l.name} {qty(used(l.id))}/{qty(l.capacity)}</span>)}
    </p>
    </div>
  )
}
