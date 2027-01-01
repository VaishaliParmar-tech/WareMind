import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useGet, useLookups } from '../api/hooks'
import CreateForm from '../components/CreateForm'
import RowActions from '../components/RowActions'
import { DataTable, Highlights, PageHeader, qty, status, Toolbar } from '../components/ui'
import { useAuth } from '../features/auth'
import EditPlace from '../features/EditPlace'
import { round, Used } from '../features/SpaceUse'
import WarehouseSummary from '../features/WarehouseSummary'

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

/** Capacity, used and free for each location. An inactive one holds no space. */
const columns = (warehouse, used, stored) => [
  { key: 'name', label: 'Location', render: (l) => <span className="whitespace-nowrap">{l.name}</span> }, { key: 'code', label: 'Code' },
  { key: 'capacity', label: 'Capacity', numeric: true, render: (l) => (l.capacity == null ? (warehouse.is_default ? 'Unlimited' : '—') : qty(l.capacity)) },
  { key: 'used', label: 'Used', numeric: true, render: (l) => <Used used={used(l.id)} size={l.capacity == null ? null : Number(l.capacity)} location={l.id} /> },
  { key: 'free', label: 'Available', numeric: true, render: (l) => (l.capacity == null || !l.is_active ? '—' : qty(round(Math.max(0, l.capacity - used(l.id))))) },
  { key: 'stored', label: 'Products stored', numeric: true, render: (l) => stored(l.id) },
  { key: 'is_active', label: 'Status', render: (l) => status(l.is_active ? 'active' : 'inactive') },
]

/** One warehouse: heading, totals, then its locations. */
function WarehouseSection({ warehouse: w, locations, totals, used, stored, opened, setOpened }) {
  const manage = useAuth().can('catalog.manage') && !w.is_default
  const [editing, setEditing] = useState(null) // the warehouse or one of its locations
  const actions = (l) => (
    <div className="flex flex-wrap items-start justify-end gap-2 2xl:flex-nowrap">
      <button type="button" className="btn-light whitespace-nowrap" onClick={() => setOpened(l)}>See contents</button>
      {manage && <RowActions row={l} path="/locations" fixed={w.capacity != null && l.is_main} onEdit={() => setEditing(l)} />}
    </div>)
  return (
    <section className="sheet">
      <div className="flex flex-wrap items-center justify-between gap-2 p-4">
        <div>
          <h2 className="flex flex-wrap items-center gap-2">{w.name}{status(w.is_active ? 'active' : 'inactive')}</h2>
          <p className="text-sm text-muted">{w.is_default ? 'Built in. Used when you do not choose another place.' : w.code}</p>
        </div>
        {manage && <RowActions row={w} path="/warehouses" onEdit={() => setEditing(w)} />}
      </div>
      {editing && <EditPlace key={`${editing.code}-${editing.id}`} warehouse={w}
        location={editing.warehouse_id ? editing : null} close={() => setEditing(null)} />}
      <WarehouseSummary warehouse={w} locations={locations} used={used} totals={totals} />
      {opened?.warehouse_id === w.id && <Contents key={opened.id} location={opened} close={() => setOpened(null)} />}
      <DataTable rows={locations} empty="No location yet. Add one to store stock here."
        columns={[...columns(w, used, stored), { key: 'a', label: '', render: actions }]} />
    </section>
  )
}

export default function Warehouses() {
  const { can } = useAuth()
  const q = useLookups()
  const summary = useGet('/locations/summary').data ?? []
  const totals = useGet('/warehouses/summary').data ?? []
  const [params] = useSearchParams()
  const [picked, setOpened] = useState(undefined)
  // A search result links here with ?location=, which opens it until something else is chosen.
  const opened = picked === undefined ? q.data?.locations.find((l) => l.id === Number(params.get('location'))) : picked
  const warehouses = [...(q.data?.warehouses ?? [])].sort((a, b) => b.is_default - a.is_default)
  const own = warehouses.filter((w) => w.is_active && !w.is_default) // the default one cannot get more locations
  const stored = (id) => summary.find((s) => s.location_id === id)?.products ?? 0
  const used = (id) => Number(summary.find((s) => s.location_id === id)?.used ?? 0)
  return (
    <>
      <PageHeader title="Warehouses" note="Each warehouse has locations. Open a location to see what is in it." />
      <Highlights page="warehouses" />
      {can('catalog.manage') && <Toolbar>
        <CreateForm title="Add warehouse" path="/warehouses" fields={[
          { name: 'code', label: 'Code' }, { name: 'name', label: 'Name' }, { name: 'capacity', label: 'Total capacity', type: 'number' }, { name: 'address', label: 'Address', optional: true }]} />
        {own.length > 0 && <CreateForm title="Add location" path="/locations" fields={[
          { name: 'warehouse_id', label: 'Warehouse', options: own.map((w) => [w.id, w.name]) },
          { name: 'code', label: 'Code' }, { name: 'name', label: 'Name' }, { name: 'capacity', label: 'Capacity', type: 'number' }]} />}
      </Toolbar>}
      {!warehouses.length && <p className="box px-3 py-6 text-muted">{q.isPending ? 'Loading…' : 'No warehouse yet. Add one to start.'}</p>}
      {warehouses.map((w) => (
        <WarehouseSection key={w.id} warehouse={w} locations={q.data.locations.filter((l) => l.warehouse_id === w.id)}
          totals={totals.find((t) => t.warehouse_id === w.id)} used={used} stored={stored} opened={opened} setOpened={setOpened} />
      ))}
    </>
  )
}
