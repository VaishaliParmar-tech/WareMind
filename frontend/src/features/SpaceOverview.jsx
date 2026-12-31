import { Link } from 'react-router-dom'
import { qty } from '../components/ui'
import { Bar } from './SpaceUse'

/** How full each warehouse is (or each location, once a warehouse is chosen). Unlimited places are left out. */
export default function SpaceOverview({ space, byLocation }) {
  if (!space.length) return null
  return (
    <section className="box mb-6 p-4">
      <h2 className="mb-2">Space used by {byLocation ? 'location' : 'warehouse'}</h2>
      <ul className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
        {space.map((s) => {
          const used = Number(s.used), size = Number(s.capacity)
          return (
            <li key={s.id}>
              <p className="flex flex-wrap justify-between gap-x-3 text-sm">
                <span className="font-medium">{s.name}</span>
                <span>{qty(used)} of {qty(size)} ({size > 0 ? Math.round((used / size) * 100) : 0}%)</span>
              </p>
              <Bar used={used} size={size} />
            </li>
          )
        })}
      </ul>
      <p className="mt-3 text-sm"><Link className="link" to="/warehouses">Manage warehouses</Link></p>
    </section>
  )
}
