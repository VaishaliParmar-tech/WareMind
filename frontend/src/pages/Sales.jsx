import { confirmAction } from '../features/feedback'
import { useState } from 'react'
import { useLookups, usePost } from '../api/hooks'
import { FilterBar } from '../components/Filters'
import { useList } from '../components/useList'
import LineItems, { blankLine, fromOrder, toItems } from '../components/LineItems'
import { DataTable, Disclosure, Highlights, ErrorText, Field, FormActions, money, orderTotal, PageHeader, Pager, Panel, qty, reveal, RowButton, status, words } from '../components/ui'
import { useAuth } from '../features/auth'

function SaleForm({ order, done }) {
  const products = useLookups().data?.products
  const [customer, setCustomer] = useState(order?.customer_name ?? '')
  const [lines, setLines] = useState(() => order?.lines.map(fromOrder) ?? [blankLine()])
  const save = usePost(() => { if (done) return done(); setCustomer(''); setLines([blankLine()]) })
  const submit = (e) => {
    e.preventDefault()
    save.mutate({ path: order ? `/sales/${order.id}` : '/sales', method: order ? 'PUT' : 'POST', body: { customer_name: customer, items: toItems(lines) } })
  }
  return (
    <form onSubmit={submit} className="space-y-4">
      <Field label="Customer"><input className="input max-w-md" required value={customer} onChange={(e) => setCustomer(e.target.value)} /></Field>
      <LineItems lines={lines} setLines={setLines} products={products} price="Sell price (Rs)" />
      <ErrorText error={save.error} />
      <button className="btn" disabled={save.isPending}>{order ? 'Save changes' : 'Save draft order'}</button>
    </form>
  )
}

/** Send all that is reserved, or lower a number to send only part of it now. */
function Send({ order, close }) {
  const held = order.lines.filter((l) => Number(l.reserved) > 0)
  const [amounts, setAmounts] = useState(() => Object.fromEntries(held.map((l) => [l.product_id, String(Number(l.reserved))])))
  const save = usePost(close)
  const submit = (e) => {
    e.preventDefault()
    const items = held.filter((l) => Number(amounts[l.product_id]) > 0).map((l) => ({ product_id: l.product_id, quantity: amounts[l.product_id] }))
    save.mutate({ path: `/sales/${order.id}/dispatch`, body: { items }, message: 'Goods sent.' })
  }
  return (
    <form ref={reveal} onSubmit={submit} className="panel">
      <h2>Send {order.order_number}</h2>
      {held.map((l) => (
        <Field key={l.product_id} label={`${l.product} (reserved ${qty(l.reserved)})`}>
          <input className="input max-w-40" type="number" min="0" step="any" max={Number(l.reserved)} value={amounts[l.product_id]}
            onChange={(e) => setAmounts({ ...amounts, [l.product_id]: e.target.value })} />
        </Field>
      ))}
      <ErrorText error={save.error} />
      <FormActions submit="Confirm dispatch" busy={save.isPending} close={close} />
    </form>
  )
}

const OPEN = ['draft', 'confirmed', 'partially_dispatched']

export default function Sales() {
  const { can } = useAuth()
  const { filters, query: q } = useList('/sales')
  const { page, setPage } = filters
  const [panel, setPanel] = useState(null) // { kind: 'send' | 'edit', order }
  const act = usePost()
  const button = (label, onClick) => <RowButton disabled={act.isPending} onClick={onClick}>{label}</RowButton>
  const cancel = async (r) => {
    const partly = r.status === 'partially_dispatched'
    const yes = await confirmAction({ title: partly ? `Cancel the rest of ${r.order_number}?` : `Cancel ${r.order_number}?`,
      body: partly ? 'Goods already sent stay sent.' : undefined, action: 'Cancel order', danger: true })
    if (yes) act.mutate({ path: `/sales/${r.id}/cancel`, notify: true, message: 'Order cancelled.' })
  }
  return (
    <>
      <PageHeader title="Sales orders" note="Reserve holds the stock for an order. Dispatch sends out all or part of it." />
      <Highlights page="sales" picked={filters.values.status} onPick={(s) => filters.set('status', s)} />
      {can('orders.manage') && <Disclosure title="New sales order"><SaleForm /></Disclosure>}
      {panel?.kind === 'send' && <Send key={panel.order.id} order={panel.order} close={() => setPanel(null)} />}
      {panel?.kind === 'edit' && (
        <Panel key={panel.order.id} scroll title={`Edit ${panel.order.order_number}`} close={() => setPanel(null)}>
          <SaleForm order={panel.order} done={() => setPanel(null)} />
        </Panel>
      )}
      <FilterBar filters={filters} fields={[{ key: 'search', type: 'search', label: 'Search number or customer' }, { key: 'status', type: 'select', label: 'Status', options: ['draft', 'confirmed', 'partially_dispatched', 'dispatched', 'cancelled'].map((s) => [s, words(s)]) }]} />
      <DataTable query={q} empty="Nothing to show. Add one, or clear the filters." columns={[
        { key: 'order_number', label: 'Number' }, { key: 'customer_name', label: 'Customer' },
        { key: 'lines', label: 'Sent / ordered', render: (r) => r.lines.map((l) => `${l.product}: ${qty(l.done)} / ${qty(l.ordered)}`).join(', ') },
        { key: 'total', label: 'Total', numeric: true, render: (r) => { const t = orderTotal(r.lines); return t == null ? '—' : money(t) } },
        { key: 'status', label: 'Status', render: (r) => status(r.status) },
        { key: 'a', label: '', render: (r) => OPEN.includes(r.status) && (
          <div className="flex flex-wrap justify-end gap-2">
            {r.status === 'draft' && can('orders.manage') && button('Edit', () => setPanel({ kind: 'edit', order: r }))}
            {can('orders.manage') && r.lines.some((l) => Number(l.ordered) - Number(l.done) > Number(l.reserved)) &&
              button('Reserve', () => act.mutate({ path: `/sales/${r.id}/reserve`, notify: true, message: 'Stock reserved.' }))}
            {can('stock.move') && r.lines.some((l) => Number(l.reserved) > 0) && button('Dispatch', () => setPanel({ kind: 'send', order: r }))}
            {can('orders.manage') && button('Cancel', () => cancel(r))}
          </div>) }]} />
      <Pager data={q.data} page={page} setPage={setPage} />
    </>
  )
}
