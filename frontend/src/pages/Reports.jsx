import { useState } from 'react'
import { Download } from 'lucide-react'
import { download, qs } from '../api/client'
import { useSearchParams } from 'react-router-dom'
import { useLookups } from '../api/hooks'
import { Field, Highlights, PageHeader } from '../components/ui'
import { placeFields } from '../features/placeFilters'
import { toast } from '../features/feedback'
import ReportTable from '../features/ReportTable'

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

/** Only the filters that mean something for this report. */
function ReportFilters({ dated, by, place, setPlace, range, setRange }) {
  const lookups = useLookups().data
  const boxes = placeFields(lookups?.warehouses ?? [], lookups?.locations ?? [], place.warehouse_id)
    .filter((f) => by === 'location' || (by === 'warehouse' && f.key === 'warehouse_id'))
  const choose = (f, value) => setPlace({ ...place, [f.key]: value, ...Object.fromEntries((f.resets ?? []).map((k) => [k, ''])) })
  const date = (key, label, limit) => (
    <Field label={label}><input className="input" type="date" value={range[key]} {...limit} onChange={(e) => setRange({ ...range, [key]: e.target.value })} /></Field>)
  if (!boxes.length && !dated) return null
  return (
    <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {boxes.map((f) => (
        <Field key={f.key} label={f.label}><select className="input" value={place[f.key]} onChange={(e) => choose(f, e.target.value)}>
          <option value="">All {f.label.toLowerCase()}s</option>{f.options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select></Field>
      ))}
      {dated && date('from', 'From date', { max: range.to || undefined })}
      {dated && date('to', 'To date', { min: range.from || undefined })}
    </div>
  )
}

/** The chosen report's address, with only the filters it understands. */
function address([name, , , dated, by], place, range) {
  const params = { warehouse_id: by ? place.warehouse_id : '', location_id: by === 'location' ? place.location_id : '',
    ...(dated && { start: midnight(range.from), end: midnight(range.to, 1) }) }
  return `/reports/${name}${qs(params)}`
}

export default function Reports() {
  const [params, setParams] = useSearchParams()
  const [place, setPlace] = useState({ warehouse_id: '', location_id: '' })
  const [range, setRange] = useState({ from: '', to: '' })
  const [busy, setBusy] = useState(false)
  const report = REPORTS.find(([name]) => name === params.get('report')) ?? REPORTS[0]
  const [name, title, note, dated, by] = report
  const path = address(report, place, range)

  const save = async () => {
    setBusy(true)
    try {
      await download(path, `${name}.csv`)
      toast(`${title} downloaded.`)
    } catch (error) {
      toast(error.message, 'error')
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <PageHeader title="Reports" note="Pick a report to read it here, or download it for Excel." />
      <Highlights page="reports" />
      <div className="tabs" role="tablist" aria-label="Reports">
        {REPORTS.map(([id, label]) => (
          <button key={id} type="button" role="tab" aria-selected={id === name} onClick={() => setParams({ report: id }, { replace: true })}>{label}</button>
        ))}
      </div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-muted">{note}</p>
        <button type="button" className="btn" disabled={busy} onClick={save}><Download size={17} aria-hidden="true" />{busy ? 'Preparing…' : 'Download'}</button>
      </div>
      <ReportFilters dated={dated} by={by} place={place} setPlace={setPlace} range={range} setRange={setRange} />
      <ReportTable key={name} path={`${path}${path.includes('?') ? '&' : '?'}preview=true`} />
    </>
  )
}
