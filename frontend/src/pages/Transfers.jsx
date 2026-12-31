import { confirmAction } from '../features/feedback'
import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useGet, usePost } from '../api/hooks'
import { qs } from '../api/client'
import { Truck } from '../components/scenes'
import { FilterBar, useFilters } from '../components/Filters'
import { DataTable, ErrorText, Field, FormActions, Highlights, PageHeader, Pager, place, qty, reveal, status, when, words } from '../components/ui'
import { useAuth } from '../features/auth'
import StockForm from '../features/StockForm'

const open = (l) => Number((l.quantity - l.received - l.lost).toFixed(4))
const describe = (l) => {
  const parts = [Number(l.received) > 0 && `${qty(l.received)} arrived`, Number(l.lost) > 0 && `${qty(l.lost)} lost`].filter(Boolean)
  return `${l.product} × ${qty(l.quantity)}${parts.length ? ` (${parts.join(', ')})` : ''}`
}

/** Everything still on the way is filled in; lower a number to receive in parts or record what was lost. */
function Receive({ transfer, close }) {
  const due = transfer.lines.filter((l) => open(l) > 0)
  const [rows, setRows] = useState(() => Object.fromEntries(due.map((l) => [l.product_id, { received: String(open(l)), lost: '' }])))
  const save = usePost(close)
  const set = (id, patch) => setRows({ ...rows, [id]: { ...rows[id], ...patch } })
  const submit = async (e) => {
    e.preventDefault()
    const items = due.map((l) => ({ product_id: l.product_id, received: rows[l.product_id].received || 0, lost: rows[l.product_id].lost || 0 }))
      .filter((i) => Number(i.received) > 0 || Number(i.lost) > 0)
    if (items.some((i) => Number(i.lost) > 0) && !(await confirmAction({ title: 'Record goods as lost?', body: 'Lost goods do not come back into stock.', action: 'Record loss', danger: true }))) return
    save.mutate({ path: `/transfers/${transfer.id}/receive`, body: { items }, message: 'Transfer updated.' })
  }
  return (
    <form ref={reveal} onSubmit={submit} className="panel">
      <h2>Receive {transfer.transfer_number}</h2>
      {due.map((l) => (
        <fieldset key={l.product_id}>
          <legend className="mb-1 font-semibold">{l.product} <span className="text-sm font-normal text-muted">{qty(open(l))} on the way</span></legend>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Field label="Arrived"><input className="input" type="number" min="0" step="any" max={open(l)} value={rows[l.product_id].received}
              onChange={(e) => set(l.product_id, { received: e.target.value })} /></Field>
            <Field label="Lost on the way"><input className="input" type="number" min="0" step="any" max={open(l)} placeholder="0" value={rows[l.product_id].lost}
              onChange={(e) => set(l.product_id, { lost: e.target.value })} /></Field>
          </div>
        </fieldset>
      ))}
      <ErrorText error={save.error} />
      <FormActions submit="Confirm" busy={save.isPending} close={close} />
    </form>
  )
}

export default function Transfers() {
  const { can } = useAuth()
  const filters = useFilters()
  const { page, setPage } = filters
  const q = useGet(`/transfers${qs({ ...filters.values, page })}`)
  const act = usePost()
  const [receiving, setReceiving] = useState(null)
  const [params] = useSearchParams()
  const [adding, setAdding] = useState(params.get('action') === 'transfer')
  return (
    <>
      <PageHeader title="Transfers" note="Stock stays in transit until the other side receives it. Cancel to send it back.">
        {can('stock.move') && <button type="button" className="btn" aria-expanded={adding} onClick={() => setAdding(!adding)}>New transfer</button>}
      </PageHeader>
      <Highlights page="transfers" picked={filters.values.status} onPick={(s) => filters.set('status', s)} />
      {adding && can('stock.move') && <StockForm title="Send stock to another location" actions={['transfer']} close={() => setAdding(false)} />}
      {receiving && <Receive key={receiving.id} transfer={receiving} close={() => setReceiving(null)} />}
      <FilterBar filters={filters} fields={[{ key: 'status', type: 'select', label: 'Status', options: ['in_transit', 'received', 'cancelled'].map((s) => [s, words(s)]) }]} />
      <DataTable query={q} empty="Nothing to show. Add one, or clear the filters." columns={[
        { key: 'transfer_number', label: 'Number' }, { key: 'source', label: 'From', render: (r) => place(r.source_warehouse, r.source) },
        { key: 'destination', label: 'To', render: (r) => place(r.destination_warehouse, r.destination) },
        { key: 'lines', label: 'Items', render: (r) => r.lines.map(describe).join(', ') },
        { key: 'shipped_at', label: 'Shipped', render: (r) => when(r.shipped_at) },
        { key: 'status', label: 'Status', render: (r) => (r.status === 'in_transit'
          ? <span className="inline-flex flex-col items-end gap-1">{status(r.status)}<span className="route" aria-hidden="true"><Truck /></span></span>
          : status(r.status)) },
        { key: 'a', label: '', render: (r) => (r.status === 'in_transit' && can('stock.move')
          ? <div className="flex justify-end gap-2">
              <button className="btn-light" onClick={() => setReceiving(r)}>Receive</button>
              <button className="btn-light" disabled={act.isPending} onClick={async () => (await confirmAction({ title: `Cancel ${r.transfer_number}?`, body: 'Whatever has not arrived goes back to where it came from.', action: 'Cancel transfer', danger: true })) && act.mutate({ path: `/transfers/${r.id}/cancel`, notify: true, message: 'Transfer cancelled.' })}>Cancel</button>
            </div>
          : null) }]} />
      <Pager data={q.data} page={page} setPage={setPage} />
    </>
  )
}
