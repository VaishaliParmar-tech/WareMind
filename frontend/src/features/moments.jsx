import { useEffect, useSyncExternalStore } from 'react'
import { Forklift, Truck } from '../components/scenes'

// After stock is saved: a forklift brings goods in, a truck takes them out. One place decides which.
const KINDS = [
  [/^\/stock\/actions\/(receive|opening|customer_return)|^\/(purchases|transfers)\/\d+\/receive/, 'in'],
  [/^\/stock\/actions\/(dispatch|supplier_return)|^\/sales\/\d+\/dispatch/, 'out'],
  [/^\/transfers$/, 'move'],
]
let now = null
let nextId = 1
const listeners = new Set()
const set = (value) => { now = value; listeners.forEach((l) => l()) }
const subscribe = (l) => { listeners.add(l); return () => listeners.delete(l) }

export function celebrate(path) {
  const kind = KINDS.find(([pattern]) => pattern.test(path))?.[1]
  if (kind) set({ kind, id: nextId++ })
}

export function Moments() {
  const moment = useSyncExternalStore(subscribe, () => now)
  useEffect(() => {
    if (!moment) return
    const done = setTimeout(() => set(null), 2500)
    return () => clearTimeout(done)
  }, [moment])
  if (!moment) return null
  return (
    <div key={moment.id} className={`moment ${moment.kind === 'in' ? 'moment-back' : ''}`} aria-hidden="true">
      <div>{moment.kind === 'out' ? <Truck /> : <Forklift />}</div>
    </div>
  )
}
