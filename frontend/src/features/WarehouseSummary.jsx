import { money, qty } from '../components/ui'
import SpaceMap from './SpaceMap'
import { round } from './SpaceUse'

/** What a new location could take: only the empty part of the main location. */
function spare(locations, used) {
  const main = locations.find((l) => l.is_main)
  return main ? round(Math.max(0, Number(main.capacity) - used(main.id))) : 0
}

function Capacity({ capacity, taken, locations, used }) {
  if (capacity == null) return <p className="text-sm">Unlimited capacity. {qty(taken)} used.</p>
  const size = Number(capacity)
  return (
    <div>
      <p className="flex flex-wrap justify-between gap-x-4 text-sm">
        <span><b>{qty(taken)}</b> of {qty(size)} used ({size > 0 ? Math.round((taken / size) * 100) : 0}%)</span>
        <span>{qty(round(Math.max(0, size - taken)))} free</span>
      </p>
      <div className="mt-2"><SpaceMap locations={locations} used={used} /></div>
      <p className="mt-1 text-sm text-muted">A new location can take up to {qty(spare(locations, used))}.</p>
    </div>
  )
}

/** The totals for one warehouse. Space comes from its locations, products and value from the server. */
export default function WarehouseSummary({ warehouse, locations, used, totals }) {
  const taken = round(locations.reduce((sum, l) => sum + used(l.id), 0))
  const facts = [
    ['Active locations', qty(locations.filter((l) => l.is_active).length)],
    ['Products stored', qty(totals?.products ?? 0)],
    ['Stock value', money(totals?.value ?? 0)],
    ['Address', warehouse.address || 'Not added'],
  ]
  return (
    <div className="space-y-3 border-t border-rule p-4">
      <Capacity capacity={warehouse.capacity} taken={taken} locations={locations} used={used} />
      <dl className="flex flex-wrap gap-x-10 gap-y-2">
        {facts.map(([label, value]) => (
          <div key={label} className="min-w-0">
            <dt className="text-sm text-muted">{label}</dt>
            <dd className="font-semibold break-words">{value}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
