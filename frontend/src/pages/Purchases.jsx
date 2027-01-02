import { confirmAction } from '../features/feedback'
import { useState } from 'react'
import { useLookups, usePost } from '../api/hooks'
import { FilterBar } from '../components/Filters'
import { useList } from '../components/useList'
import Suppliers from '../features/Suppliers'
import LineItems, { blankLine, fromOrder, toItems } from '../components/LineItems'
import { DataTable, Disclosure, Highlights, ErrorText, Field, FormActions, money, orderTotal, PageHeader, Pager, Panel, qty, reveal, RowButton, status, Toolbar, words } from '../components/ui'
import { useAuth } from '../features/auth'
import PlacePicker from '../components/PlacePicker'
import { activeLocations, defaultWarehouse } from '../features/options'

function PurchaseForm({ lookups, order, done }) {
  const [supplier, setSupplier] = useState(order ? String(order.supplier_id) : '')
  const [chosen, setWarehouse] = useState(order ? String(order.warehouse_id) : null)
  const warehouse = chosen ?? defaultWarehouse(lookups)
  const [expected, setExpected] = useState(order?.expected_date ?? '')
  const [lines, setLines] = useState(() => order?.lines.map(fromOrder) ?? [blankLine()])
  const save = usePost(() => (done ? done() : setLines([blankLine()])))
  const submit = (e) => {
    e.preventDefault()
    save.mutate({ path: order ? `/purchases/${order.id}` : '/purchases', method: order ? 'PUT' : 'POST',
      body: { supplier_id: Number(supplier), warehouse_id: Number(warehouse), expected_date: expected || null, items: toItems(lines) } })
  }
  return (
    <form onSubmit={submit} className="space-y-4">
      <div className="grid gap-3 sm:grid-cols-3">
        <Field label="Supplier"><select className="input" required value={supplier} onChange={(e) => setSupplier(e.target.value)}>
          <option value="">Select…</option>{lookups?.suppliers.filter((s) => s.is_active).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select></Field>
        <Field label="Warehouse"><select className="input" required value={warehouse} onChange={(e) => setWarehouse(e.target.value)}>
          <option value="">Select…</option>{lookups?.warehouses.filter((w) => w.is_active).map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
        </select></Field>
        <Field label="Expected date"><input className="input" type="date" value={expected} onChange={(e) => setExpected(e.target.value)} /></Field>
      </div>
      <LineItems lines={lines} setLines={setLines} products={lookups?.products} price="Buy price (Rs)" suggestCost />
      <ErrorText error={save.error} />
      <button className="btn" disabled={save.isPending}>{order ? 'Save changes' : 'Save draft order'}</button>
    </form>
  )
}

function Receive({ order, lookups, close }) {
  const open = order.lines.filter((l) => Number(l.ordered) > Number(l.done))
  const due = (l) => Number((l.ordered - l.done).toFixed(4))
  const [picked, setLocation] = useState(null)
  const inside = activeLocations(lookups, order.warehouse_id)
  // The goods arrive at the order's warehouse, so its main location is filled in.
  const location = picked ?? String((inside.find((l) => l.is_main) ?? inside[0])?.id ?? '')
  const [rows, setRows] = useState(() => Object.fromEntries(open.map((l) => [l.product_id, { quantity: String(due(l)), rejected: '', reject_reason: '' }])))
  const save = usePost(close)
  const set = (id, patch) => setRows({ ...rows, [id]: { ...rows[id], ...patch } })
  const submit = (e) => {
    e.preventDefault()
    const items = open.map((l) => ({ product_id: l.product_id, quantity: rows[l.product_id].quantity || 0,
      rejected: rows[l.product_id].rejected || 0, reject_reason: rows[l.product_id].reject_reason || null }))
      .filter((i) => Number(i.quantity) > 0 || Number(i.rejected) > 0)
    save.mutate({ path: `/purchases/${order.id}/receive`, body: { location_id: Number(location), items }, message: 'Receipt saved.' })
  }
  return (
    <form ref={reveal} onSubmit={submit} className="panel">
      <h2>Receive {order.po_number}</h2>
      <div className="grid max-w-xl gap-3 sm:grid-cols-2">
        <PlacePicker locations={inside} value={location} onChange={setLocation} />
      </div>
      {open.map((l) => (
        <fieldset key={l.product_id}>
          <legend className="mb-1 font-semibold">{l.product} <span className="text-sm font-normal text-muted">still due {qty(due(l))}</span></legend>
          <div className="grid gap-3 sm:grid-cols-4">
            <Field label="Accepted"><input className="input" type="number" min="0" step="any" max={due(l)} value={rows[l.product_id].quantity}
              onChange={(e) => set(l.product_id, { quantity: e.target.value })} /></Field>
            <Field label="Rejected"><input className="input" type="number" min="0" step="any" placeholder="0" value={rows[l.product_id].rejected}
              onChange={(e) => set(l.product_id, { rejected: e.target.value })} /></Field>
            {Number(rows[l.product_id].rejected) > 0 && (
              <div className="sm:col-span-2"><Field label="Why rejected"><input className="input" required value={rows[l.product_id].reject_reason}
                onChange={(e) => set(l.product_id, { reject_reason: e.target.value })} /></Field></div>
            )}
          </div>
        </fieldset>
      ))}
      <p className="text-sm text-muted">Rejected goods do not enter stock and stay due from the supplier.</p>
      <ErrorText error={save.error} />
      <FormActions submit="Confirm receipt" busy={save.isPending} close={close} />
    </form>
  )
}

export default function Purchases() {
  const { can } = useAuth()
  const { filters, query: q } = useList('/purchases')
  const { page, setPage } = filters
  const [receiving, setReceiving] = useState(null)
  const [editing, setEditing] = useState(null)
  const lookups = useLookups().data
  const act = usePost()
  const button = (label, onClick) => <RowButton disabled={act.isPending} onClick={onClick}>{label}</RowButton>
  return (
    <>
      <PageHeader title="Purchase orders" />
      <Highlights page="purchases" picked={filters.values.status} onPick={(s) => filters.set('status', s)} />
      {can('orders.manage') && <Toolbar>
        <Disclosure title="New purchase order"><PurchaseForm lookups={lookups} /></Disclosure>
        <Disclosure title="Suppliers"><Suppliers /></Disclosure>
      </Toolbar>}
      {editing && (
        <Panel key={editing.id} scroll title={`Edit ${editing.po_number}`} close={() => setEditing(null)}>
          <PurchaseForm lookups={lookups} order={editing} done={() => setEditing(null)} />
        </Panel>
      )}
      {receiving && <Receive key={receiving.id} order={receiving} lookups={lookups} close={() => setReceiving(null)} />}
      <FilterBar filters={filters} fields={[{ key: 'search', type: 'search', label: 'Search number or supplier' }, { key: 'status', type: 'select', label: 'Status', options: ['draft', 'approved', 'partially_received', 'received', 'cancelled'].map((s) => [s, words(s)]) }]} />
      <DataTable query={q} empty="Nothing to show. Add one, or clear the filters." columns={[
        { key: 'po_number', label: 'Number' }, { key: 'supplier', label: 'Supplier' }, { key: 'warehouse', label: 'Warehouse' },
        { key: 'lines', label: 'Received / ordered', render: (r) => r.lines.map((l) => `${l.product}: ${qty(l.done)} / ${qty(l.ordered)}${Number(l.rejected) > 0 ? ` (${qty(l.rejected)} rejected)` : ''}`).join(', ') },
        { key: 'total', label: 'Total', numeric: true, render: (r) => { const t = orderTotal(r.lines); return t == null ? '—' : money(t) } },
        { key: 'status', label: 'Status', render: (r) => status(r.status) },
        { key: 'a', label: '', render: (r) => (
          <div className="flex flex-wrap justify-end gap-2">
            {r.status === 'draft' && can('orders.manage') && button('Edit', () => setEditing(r))}
            {r.status === 'draft' && can('orders.manage') && button('Approve', () => act.mutate({ path: `/purchases/${r.id}/approve`, notify: true, message: 'Order approved.' }))}
            {['draft', 'approved'].includes(r.status) && can('orders.manage') && button('Cancel', () => confirmAction({ title: `Cancel ${r.po_number}?`, action: 'Cancel order', danger: true }).then((yes) => yes && act.mutate({ path: `/purchases/${r.id}/cancel`, notify: true, message: 'Order cancelled.' })))}
            {['approved', 'partially_received'].includes(r.status) && can('stock.move') && button('Receive', () => setReceiving(r))}
          </div>) }]} />
      <Pager data={q.data} page={page} setPage={setPage} />
    </>
  )
}
