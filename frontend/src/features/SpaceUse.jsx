import { Link } from 'react-router-dom'
import { qty } from '../components/ui'
import { useAuth } from './auth'

export const round = (n) => Number(n.toFixed(4))

/** A thin bar showing how full something is; turns red from 90%. */
export function Bar({ used, size }) {
  const share = size > 0 ? Math.min(100, (used / size) * 100) : used > 0 ? 100 : 0
  return (
    <span className="mt-1 block h-1.5 overflow-hidden rounded-full bg-rule" aria-hidden="true">
      <span className={`block h-full ${used > 0 && share >= 90 ? 'bg-out' : 'bg-in'}`} style={{ width: `${share}%` }} />
    </span>
  )
}

/** Space used at one location, with a way out when it holds more than it should. */
export function Used({ used, size, location }) {
  const can = useAuth().can('stock.move')
  if (size == null) return qty(used)
  return (
    <span className="inline-block min-w-24 text-right">
      {qty(used)}
      <Bar used={used} size={size} />
      {used > size && (
        <span className="mt-1 ml-auto block max-w-36 text-sm font-medium whitespace-normal text-out">Over by {qty(round(used - size))}.{' '}
          {can && <Link className="link whitespace-nowrap" to={`/transfers?action=transfer&from=${location}`}>Move stock</Link>}</span>
      )}
    </span>
  )
}
