import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { useGet } from '../api/hooks'
import RowActions from '../components/RowActions'
import { DataTable, qty, status } from '../components/ui'
import { useAuth } from './auth'
import { usePlaces } from './places'
import { round, Used } from './SpaceUse'

const name = (title, row) => (
  <span className="flex flex-wrap items-center gap-2 font-medium">{title}{!row.is_active && status('inactive')}</span>
)
const codeColumn = (hidden) => ({ key: 'code', label: 'Code', render: (r) => (hidden(r) ? '—' : <span className="whitespace-nowrap">{r.code}</span>) })

const Add = ({ to, children }) => <Link className="btn mb-4" to={to}><Plus size={17} aria-hidden="true" />{children}</Link>

/** One line per warehouse: how much it can hold, how much is allocated and how much is free. */
export function WarehouseReport() {
  const manage = useAuth().can('catalog.manage')
  const { loading, warehouses, taken, allocated } = usePlaces()
  const size = (w, value) => (w.capacity == null ? '—' : qty(value))
  const columns = [
    { key: 'name', label: 'Warehouse', render: (w) => name(<Link className="link" to={`${w.id}`}>{w.name}</Link>, w) },
    codeColumn((w) => w.is_default),
    { key: 'capacity', label: 'Capacity', numeric: true, render: (w) => (w.capacity == null ? 'Unlimited' : qty(w.capacity)) },
    { key: 'allocated', label: 'Allocated', numeric: true, render: (w) => size(w, allocated(w)) },
    { key: 'used', label: 'Used', numeric: true, render: (w) => qty(taken(w)) },
    { key: 'free', label: 'Free', numeric: true, render: (w) => size(w, round(Math.max(0, w.capacity - taken(w)))) },
    { key: 'a', label: '', render: (w) => (manage && !w.is_default
      ? <RowActions row={w} path="/warehouses" editTo={`${w.id}/edit`} /> : null) },
  ]
  return (
    <>
      {manage && <Add to="new">Add warehouse</Add>}
      <DataTable rows={warehouses} columns={columns} empty={loading ? 'Loading…' : 'No warehouse yet. Add one to start.'} />
      <p className="mt-2 text-sm text-muted">Allocated: space given to added locations. Used: space holding stock. Free: capacity minus used.</p>
    </>
  )
}

/** What is stored at one location, loaded only when opened. */
function Contents({ location, close }) {
  const { can } = useAuth()
  const q = useGet(`/stock?location_id=${location.id}&size=100`, { placeholderData: undefined })
  return (
    <section className="panel">
      <div className="panel-head flex-wrap">
        <h2>Stored in {location.name}</h2>
        <div className="flex items-center gap-3">
          {can('stock.move') && q.data?.total > 0 && <Link className="btn-light" to={`/transfers?action=transfer&from=${location.id}`}>Transfer from here</Link>}
          <button type="button" className="link text-sm" onClick={close}>Close</button>
        </div>
      </div>
      <DataTable query={q} empty="This location is empty." columns={[
        { key: 'product', label: 'Product' }, { key: 'sku', label: 'SKU' },
        { key: 'on_hand', label: 'Physical', numeric: true, render: (r) => `${qty(r.on_hand)} ${r.unit}` },
        { key: 'available', label: 'Available', numeric: true, render: (r) => qty(r.available) }]} />
      {q.data?.total > 100 && <p className="text-sm text-muted">Showing the first 100. See all under Stock.</p>}
    </section>
  )
}

function locationColumns({ warehouses, used }, manage, open) {
  const home = (l) => warehouses.find((w) => w.id === l.warehouse_id)
  const actions = (l) => (
    <div className="flex flex-wrap items-center justify-end gap-2">
      <button type="button" className="btn-light whitespace-nowrap" onClick={() => open(l)}>See contents</button>
      {manage && !home(l)?.is_default && <RowActions row={l} path="/locations" editTo={`${l.id}/edit`}
        fixed={home(l)?.capacity != null && l.is_main} />}
    </div>)
  return [
    { key: 'name', label: 'Location', render: (l) => name(<Link className="link" to={`${l.id}`}>{l.name}</Link>, l) },
    codeColumn((l) => home(l)?.is_default),
    { key: 'warehouse', label: 'Warehouse', render: (l) => home(l)?.name },
    { key: 'capacity', label: 'Capacity', numeric: true, render: (l) => (l.capacity == null ? (home(l)?.is_default ? 'Unlimited' : '—') : qty(l.capacity)) },
    { key: 'used', label: 'Used', numeric: true, render: (l) => <Used used={used(l.id)} size={l.capacity == null ? null : Number(l.capacity)} location={l.id} /> },
    { key: 'free', label: 'Free', numeric: true, render: (l) => (l.capacity == null || !l.is_active ? '—' : qty(round(Math.max(0, l.capacity - used(l.id))))) },
    { key: 'a', label: '', render: actions },
  ]
}

/** One line per location, for all warehouses or one of them. */
export function LocationReport() {
  const manage = useAuth().can('catalog.manage')
  const places = usePlaces()
  const [params, setParams] = useSearchParams()
  const [picked, setOpened] = useState(undefined)
  // A search result links here with ?location=, which opens it until something else is chosen.
  const opened = picked === undefined ? places.locations.find((l) => l.id === Number(params.get('location'))) : picked
  const warehouse = params.get('warehouse') ?? ''
  const rows = places.locations.filter((l) => !warehouse || l.warehouse_id === Number(warehouse))
  return (
    <>
      <div className="flex flex-wrap items-start justify-between gap-x-3">
        {manage && <Add to="new">Add location</Add>}
        <select className="input mb-4 w-full sm:w-64" aria-label="Show warehouse" value={warehouse}
          onChange={(e) => setParams(e.target.value ? { warehouse: e.target.value } : {})}>
          <option value="">All warehouses</option>
          {places.warehouses.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
        </select>
      </div>
      {opened && <Contents key={opened.id} location={opened} close={() => setOpened(null)} />}
      <DataTable rows={rows} empty={places.loading ? 'Loading…' : 'No location yet.'} columns={locationColumns(places, manage, setOpened)} />
    </>
  )
}
