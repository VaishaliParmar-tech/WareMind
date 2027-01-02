import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, Pencil } from 'lucide-react'
import { PageHeader, qty, status } from '../components/ui'
import { useAuth } from './auth'
import { usePlaces } from './places'
import { round } from './SpaceUse'

const free = (size, used) => (size == null ? '—' : qty(round(Math.max(0, size - used))))

/** One saved record, read only, with Edit and Back. */
function Preview({ row, title, back, edit, facts, children }) {
  return (
    <>
      <PageHeader title={title} />
      <dl className="box grid max-w-3xl gap-px bg-rule sm:grid-cols-2">
        {[...facts, ['Status', status(row.is_active ? 'active' : 'inactive')]].map(([label, value]) => (
          <div key={label} className="bg-card px-4 py-3">
            <dt className="text-sm text-muted">{label}</dt>
            <dd className="font-medium break-words">{value}</dd>
          </div>
        ))}
      </dl>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <Link className="btn-light" to={back}><ArrowLeft size={16} aria-hidden="true" />Back</Link>
        {edit && <Link className="btn" to={edit}><Pencil size={16} aria-hidden="true" />Edit</Link>}
        {children}
      </div>
    </>
  )
}

const Missing = ({ wait, back }) => (wait
  ? <p className="text-muted">Loading…</p>
  : <p>Not found. <Link className="link" to={back}>Back to the list</Link></p>)

export function WarehousePreview() {
  const id = Number(useParams().id)
  const manage = useAuth().can('catalog.manage')
  const { loading, fetching, warehouses, taken, allocated } = usePlaces()
  const w = warehouses.find((x) => x.id === id)
  if (!w) return <Missing wait={loading || fetching} back="/warehouses" />
  const size = w.capacity
  const facts = [['Code', w.is_default ? '—' : w.code], ['Address', w.address || '—'], ['Capacity', size == null ? 'Unlimited' : qty(size)],
    ['Allocated', size == null ? '—' : qty(allocated(w))], ['Used', qty(taken(w))], ['Free', free(size, taken(w))]]
  return (
    <Preview row={w} title={w.name} back="/warehouses" facts={facts} edit={manage && !w.is_default ? `/warehouses/${id}/edit` : null}>
      <Link className="link" to={`/warehouses/locations?warehouse=${id}`}>See its locations</Link>
    </Preview>
  )
}

export function LocationPreview() {
  const id = Number(useParams().id)
  const manage = useAuth().can('catalog.manage')
  const { loading, fetching, warehouses, locations, used } = usePlaces()
  const l = locations.find((x) => x.id === id)
  const home = warehouses.find((w) => w.id === l?.warehouse_id)
  if (!home) return <Missing wait={loading || fetching} back="/warehouses/locations" />
  const size = l.capacity
  const facts = [['Code', home.is_default ? '—' : l.code], ['Warehouse', home.name],
    ['Capacity', size == null ? (home.is_default ? 'Unlimited' : '—') : qty(size)], ['Used', qty(used(id))], ['Free', free(size, used(id))]]
  return (
    <Preview row={l} title={l.name} back="/warehouses/locations" facts={facts} edit={manage && !home.is_default ? `/warehouses/locations/${id}/edit` : null}>
      <Link className="link" to={`/warehouses/locations?location=${id}`}>See contents</Link>
    </Preview>
  )
}
