import { useState } from 'react'
import { Download } from 'lucide-react'
import { download, qs } from '../api/client'
import { useLookups } from '../api/hooks'
import { Field, Highlights, PageHeader } from '../components/ui'
import { placeFields } from '../features/placeFilters'
import { toast } from '../features/feedback'

// [address, title, what is inside, filtered by date, narrowest place it can be filtered by]
const REPORTS = [
  ['stock-summary', 'Stock report', 'One row per product: on hand, free to use, value and status.', false, 'location'],
  ['stock', 'Stock on hand', 'Every product in every location, with its value.', false, 'location'],
  ['low-stock', 'Low stock', 'Products at or below their reorder point.', false, 'warehouse'],
  ['movements', 'Stock history', 'Every change, who made it and why.', true, 'location'],
  ['purchases', 'Purchase orders', 'Ordered and received, line by line.', true, 'warehouse'],
  ['sales', 'Sales orders', 'Ordered and sent, line by line.', true],
]

/** Midnight at the start of a date in the viewer's time zone, optionally a day later. */
const midnight = (date, addDays = 0) => {
  if (!date) return ''
  const d = new Date(`${date}T00:00`)
  d.setDate(d.getDate() + addDays)
  return d.toISOString()
}

export default function Reports() {
  const lookups = useLookups().data
  const [place, setPlace] = useState({ warehouse_id: '', location_id: '' })
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [busy, setBusy] = useState('')

  const get = async (name, title, dated, by) => {
    setBusy(name)
    try {
      const params = { warehouse_id: by ? place.warehouse_id : '', location_id: by === 'location' ? place.location_id : '', ...(dated && { start: midnight(from), end: midnight(to, 1) }) }
      await download(`/reports/${name}${qs(params)}`, `${name}.csv`)
      toast(`${title} downloaded.`)
    } catch (error) {
      toast(error.message, 'error')
    } finally {
      setBusy('')
    }
  }

  const boxes = placeFields(lookups?.warehouses ?? [], lookups?.locations ?? [], place.warehouse_id)
  const choose = (f, value) => setPlace((p) => ({ ...p, [f.key]: value, ...Object.fromEntries((f.resets ?? []).map((k) => [k, ''])) }))

  return (
    <>
      <PageHeader title="Reports" note="CSV files that open in Excel or Google Sheets. Up to 20,000 rows each." />
      <Highlights page="reports" />
      <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {boxes.map((f) => (
          <Field key={f.key} label={f.label}><select className="input" value={place[f.key]} onChange={(e) => choose(f, e.target.value)}>
            <option value="">All {f.label.toLowerCase()}s</option>{f.options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select></Field>
        ))}
        <Field label="From date (history and orders)"><input className="input" type="date" value={from} max={to || undefined} onChange={(e) => setFrom(e.target.value)} /></Field>
        <Field label="To date"><input className="input" type="date" value={to} min={from || undefined} onChange={(e) => setTo(e.target.value)} /></Field>
      </div>
      <p className="mb-3 text-sm text-muted">Sales orders are not tied to a warehouse. Low stock and purchase orders can be narrowed by warehouse only.</p>
      <ul className="box divide-y divide-rule">
        {REPORTS.map(([name, title, note, dated, by]) => (
          <li key={name} className="flex flex-wrap items-center gap-3 px-4 py-3">
            <div className="min-w-0 flex-1 basis-48"><h2 className="text-lg">{title}</h2><p className="text-sm text-muted">{note}</p></div>
            <button type="button" className="btn" disabled={!!busy} aria-label={`Download ${title}`} onClick={() => get(name, title, dated, by)}>
              <Download size={17} aria-hidden="true" />{busy === name ? 'Preparing…' : 'Download'}</button>
          </li>
        ))}
      </ul>
    </>
  )
}
