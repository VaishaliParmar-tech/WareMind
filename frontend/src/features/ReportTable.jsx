import { useGet } from '../api/hooks'
import { DataTable, qty, status } from '../components/ui'

// Internal columns the CSV keeps but nobody needs to read on screen.
const HIDDEN = ['id', 'transaction_id', 'transaction_type', 'needs_reorder']
const LABELS = { sku: 'SKU', po_number: 'Order', order_number: 'Order', qty_ordered: 'Ordered', qty_received: 'Received',
  qty_dispatched: 'Sent', on_hand: 'On hand', created_at: 'Date', movement_type: 'Type', balance_after: 'Balance after',
  customer_name: 'Customer', line_total: 'Line total' }
const NUMBERS = ['quantity', 'balance_after', 'on_hand', 'reserved', 'available', 'reorder_point', 'unit_cost', 'value',
  'qty_ordered', 'qty_received', 'qty_dispatched', 'unit_price', 'line_total']

const title = (key) => LABELS[key] ?? key.charAt(0).toUpperCase() + key.slice(1).replaceAll('_', ' ')

function cell(key, value) {
  if (value == null || value === '') return '—'
  if (key === 'created_at') return new Date(value).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
  if (key === 'status') return status(value)
  if (key === 'movement_type') return title(value)
  return NUMBERS.includes(key) ? qty(value) : value
}

/** A report read on screen: its first rows, in the same order as the CSV. */
export default function ReportTable({ path }) {
  const q = useGet(path, { placeholderData: undefined })
  const columns = (q.data?.columns ?? []).filter((k) => !HIDDEN.includes(k))
    .map((k) => ({ key: k, label: title(k), numeric: NUMBERS.includes(k), render: (r) => cell(k, r[k]) }))
  return (
    <>
      <DataTable query={q} rows={q.data?.rows} columns={columns} empty="Nothing in this report yet." />
      {q.data?.more && <p className="mt-2 text-sm text-muted">Showing the first 100 rows. Download to see all.</p>}
    </>
  )
}
