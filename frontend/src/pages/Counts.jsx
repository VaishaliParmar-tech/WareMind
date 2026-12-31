import { confirmAction } from '../features/feedback'
import { useState } from 'react'
import { useGet, useLookups, usePost } from '../api/hooks'
import { DataTable, ErrorText, Highlights, Field, PageHeader, Pager, place, qty, status, when } from '../components/ui'
import PlacePicker from '../components/PlacePicker'
import { useAuth } from '../features/auth'
import { activeLocations, defaultLocation } from '../features/options'

function Detail({ id, close }) {
  const { can } = useAuth()
  const { data, error } = useGet(`/counts/${id}`, { placeholderData: undefined })
  const products = useLookups().data?.products ?? []
  const [entered, setEntered] = useState({})
  const [extra, setExtra] = useState('')
  const [added, setAdded] = useState([])
  const act = usePost()
  if (!data) return error ? <ErrorText error={error} /> : <p>Loading…</p>
  const counting = data.status === 'counting'
  const rows = [...data.items, ...added]
  const submit = (e) => {
    e.preventDefault()
    act.mutate({ path: `/counts/${id}/submit`, body: { items: rows.map((r) => ({ product_id: r.product_id, counted_qty: entered[r.product_id] })) } })
  }
  return (
    <form onSubmit={submit} className="panel">
      <h2>{counting ? 'Enter what you physically find' : 'Count result'}</h2>
      {rows.length === 0 && <p className="text-muted">The system expects nothing here. Add anything you find.</p>}
      {rows.map((r) => (
        <div key={r.product_id} className="flex flex-wrap items-center gap-3 text-sm">
          <span className="min-w-48">{r.sku} — {r.product}</span>
          {counting
            ? <input aria-label={`Counted ${r.product}`} className="input max-w-32" type="number" min="0" step="any" required
                value={entered[r.product_id] ?? ''} onChange={(e) => setEntered({ ...entered, [r.product_id]: e.target.value })} />
            : <span>Expected {qty(r.system_qty)}, counted {qty(r.counted_qty)}, <b className={Number(r.variance) ? 'text-out' : 'text-in'}>difference {qty(r.variance)}</b></span>}
        </div>
      ))}
      {counting && (
        <div className="flex gap-2">
          <select aria-label="Found another product" className="input max-w-xs" value={extra} onChange={(e) => setExtra(e.target.value)}>
            <option value="">Found another product…</option>
            {products.filter((p) => p.is_active && !rows.some((r) => r.product_id === p.id)).map((p) => <option key={p.id} value={p.id}>{p.sku} — {p.name}</option>)}
          </select>
          <button type="button" className="btn-light" disabled={!extra} onClick={() => {
            const p = products.find((x) => x.id === Number(extra))
            setAdded([...added, { product_id: p.id, sku: p.sku, product: p.name }]); setExtra('')
          }}>Add</button>
        </div>
      )}
      <ErrorText error={act.error} />
      <div className="flex flex-wrap gap-2">
        {counting && <button className="btn" disabled={act.isPending || !rows.length}>Submit count</button>}
        {data.status === 'submitted' && can('count.approve') && <button type="button" className="btn" disabled={act.isPending}
          onClick={() => act.mutate({ path: `/counts/${id}/approve`, message: 'Count approved and stock adjusted.' })}>Approve and adjust stock</button>}
        {['counting', 'submitted'].includes(data.status) && <button type="button" className="btn-light" disabled={act.isPending}
          onClick={async () => (await confirmAction({ title: 'Cancel this count?', body: 'Entered figures are not applied to stock.', action: 'Cancel count', danger: true })) && act.mutate({ path: `/counts/${id}/cancel`, message: 'Count cancelled.' })}>Cancel count</button>}
        <button type="button" className="btn-light" onClick={close}>Close</button>
      </div>
    </form>
  )
}

export default function Counts() {
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState(null)
  const [picked, setLocation] = useState(null)
  const q = useGet(`/counts?page=${page}`)
  const lookups = useLookups().data
  const location = picked ?? defaultLocation(lookups)
  const start = usePost((d) => setSelected(d.id))
  return (
    <>
      <PageHeader title="Stock counts" note="Count what is really there. The expected figure stays hidden until you submit." />
      <Highlights page="counts" />
      <form className="panel max-w-2xl" onSubmit={(e) => { e.preventDefault(); start.mutate({ path: '/counts', body: { location_id: Number(location) } }) }}>
        <h2>Start a count</h2>
        <div className="flex flex-wrap items-end gap-3">
        <PlacePicker locations={activeLocations(lookups)} value={location} onChange={setLocation} />
        <button className="btn" disabled={start.isPending}>Start count</button>
        <ErrorText error={start.error} />
        </div>
      </form>
      {selected && <Detail key={selected} id={selected} close={() => setSelected(null)} />}
      <DataTable query={q} columns={[
        { key: 'count_number', label: 'Number' }, { key: 'location', label: 'Location', render: (r) => place(r.warehouse, r.location) }, { key: 'counter', label: 'Counted by' },
        { key: 'created_at', label: 'Started', render: (r) => when(r.created_at) },
        { key: 'status', label: 'Status', render: (r) => status(r.status) },
        { key: 'a', label: '', render: (r) => <button className="btn-light" onClick={() => setSelected(r.id)}>Open</button> }]} />
      <Pager data={q.data} page={page} setPage={setPage} />
    </>
  )
}
