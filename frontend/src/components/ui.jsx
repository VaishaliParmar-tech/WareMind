import { Forklift, Loading } from './scenes'
import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { AlertCircle, KeyRound, Plus } from 'lucide-react'
import { useGet } from '../api/hooks'
import { pages } from '../routes'

export function PageHeader({ title, note, children }) {
  const { pathname } = useLocation()
  const Icon = pages.find((p) => p.path === pathname)?.icon ?? KeyRound
  return (
    <header className="mb-5 flex flex-wrap items-center justify-between gap-3">
      <div className="flex items-center gap-3">
        <span className="pop grid size-12 shrink-0 place-items-center rounded-xl bg-deep text-signal shadow-card"><Icon size={24} aria-hidden="true" /></span>
        <div>
          <h1 className="leading-tight">{title}</h1>
          {note && <p className="max-w-prose text-muted">{note}</p>}
        </div>
      </div>
      {children && <div className="flex w-full flex-wrap gap-2 sm:w-auto">{children}</div>}
    </header>
  )
}

/** Counts up to the value once when it appears. */
export function CountUp({ value }) {
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const [shown, setShown] = useState(still ? value : 0)
  useEffect(() => {
    if (still) return setShown(value)
    let frame
    const from = performance.now()
    const step = (now) => {
      const t = Math.min(1, (now - from) / 800)
      setShown(Math.round(value * (1 - (1 - t) ** 3)))
      if (t < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [value, still])
  // Big numbers are shortened (₹1.5Cr) so they fit a small card; hovering shows the exact figure.
  if (value >= 100000) return <span title={value.toLocaleString('en-IN')}>{shown.toLocaleString('en-IN', { notation: 'compact', maximumFractionDigits: 2 })}</span>
  return shown.toLocaleString('en-IN')
}

/** Key numbers for a screen. With onPick, the status tiles also filter the list below. */
export function Highlights({ page, picked, onPick }) {
  const { data } = useGet(`/highlights/${page}`)
  if (!data) return <div className="mb-5 h-20" />
  return (
    <div className="mb-5 grid grid-cols-2 gap-3 lg:grid-cols-[repeat(auto-fit,minmax(9rem,1fr))]">
      {data.map((item, i) => {
        const clickable = onPick && item.status
        const on = clickable && picked === item.status
        const Tag = clickable ? 'button' : 'div'
        const dark = on || item.money
        return (
          <Tag key={item.label} style={{ animationDelay: `${i * 70}ms` }} aria-label={clickable ? `Show ${item.label}` : undefined}
            {...(clickable ? { type: 'button', 'aria-pressed': on, onClick: () => onPick(on ? '' : item.status) } : {})}
            className={`tile rise px-4 py-3 text-left transition ${dark ? 'border-deep bg-deep text-white' : ''} ${on ? 'ring-2 ring-signal' : ''} ${clickable ? 'hover:-translate-y-0.5 hover:border-signal' : ''}`}>
            <i className="mb-2 block h-1 w-8 rounded-full bg-signal" aria-hidden="true" />
            <b className={`block font-head text-3xl leading-tight ${dark ? 'text-signal' : 'text-heading'}`}>{item.money && '₹'}<CountUp value={item.value} /></b>
            <span className={`text-sm ${dark ? 'text-white/85' : 'text-muted'}`}>{item.label}</span>
          </Tag>
        )
      })}
    </div>
  )
}

export const money = (n) => `₹${Number(n).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`
/** Sum of the priced lines, or null when no line has a price. */
export const orderTotal = (lines) => {
  const priced = lines.filter((l) => l.unit_price != null)
  return priced.length ? priced.reduce((sum, l) => sum + Number(l.ordered || 0) * Number(l.unit_price), 0) : null
}

export const ErrorText = ({ error }) => (error
  ? <p role="alert" className="flex items-start gap-2 rounded-lg border border-out/30 bg-out/10 px-3 py-2 text-sm font-medium text-out"><AlertCircle size={17} className="mt-0.5 shrink-0" aria-hidden="true" /><span className="whitespace-pre-line">{error.message}</span></p>
  : null)

export const Field = ({ label, children }) => (
  <label className="block"><span className="mb-1 block text-sm text-muted">{label}</span>{children}</label>
)

/** A titled box with a Close button, used for every form that opens in place. */
export function Panel({ title, close, scroll, children }) {
  return (
    <section ref={scroll ? reveal : undefined} className="panel">
      <div className="panel-head">
        <h2>{title}</h2>
        <button type="button" className="link text-sm" onClick={close}>Close</button>
      </div>
      {children}
    </section>
  )
}

/** A button that opens a form in place, so lists stay at the top until something needs adding. */
export function Disclosure({ title, children }) {
  const [open, setOpen] = useState(false)
  if (!open) return <button type="button" className="btn mb-4" onClick={() => setOpen(true)}><Plus size={17} aria-hidden="true" />{title}</button>
  return <Panel title={title} close={() => setOpen(false)}>{children}</Panel>
}

/** Save and Close buttons at the foot of an action form. */
export const FormActions = ({ submit, busy, close }) => (
  <div className="flex gap-2">
    <button className="btn" disabled={busy}>{submit}</button>
    <button type="button" className="btn-light" onClick={close}>Close</button>
  </div>
)

/** A small button inside a table row. */
export const RowButton = ({ children, ...props }) => <button type="button" className="btn-light" {...props}>{children}</button>

export const Toolbar = ({ children }) => <div className="flex flex-wrap items-start gap-x-2">{children}</div>

/** Asks for one line of text where the button was, instead of a browser pop-up. */
export function AskText({ button, label, initial = '', submit, onSubmit, disabled, ...inputProps }) {
  const [value, setValue] = useState(null)
  if (value === null) return <button type="button" className="btn-light" disabled={disabled} onClick={() => setValue(initial)}>{button}</button>
  return (
    <form className="flex flex-wrap items-center justify-end gap-2" onSubmit={(e) => {
      e.preventDefault()
      const text = value.trim()
      if (text && text !== initial) onSubmit(text)
      setValue(null)
    }}>
      <input className="input w-44" aria-label={label} placeholder={label} autoFocus required value={value}
        onChange={(e) => setValue(e.target.value)} onKeyDown={(e) => e.key === 'Escape' && setValue(null)} {...inputProps} />
      <button className="btn-light">{submit}</button>
      <button type="button" className="link text-sm" onClick={() => setValue(null)}>Keep as is</button>
    </form>
  )
}

/** Brings a panel into view when it opens from a button further down the page. */
export const reveal = (element) => element?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })

/** columns: [{ key, label, numeric?, render?(row) }] */
export function DataTable({ columns, query, rows = query?.data?.items ?? query?.data, empty = 'Nothing here yet.' }) {
  const box = 'box px-3 py-6 text-muted'
  if (query?.isPending) return <div className={box}><Loading /></div>
  if (query?.error && !rows) return <div className={box}><ErrorText error={query.error} /></div>
  if (!rows?.length) return <div className={`${box} flex items-center gap-4`}><Forklift className="h-16 shrink-0" load={false} /><p>{empty}</p></div>
  return (
    <div className="box overflow-x-auto">
      <table className="register">
        <thead><tr>{columns.map((c) => <th key={c.key} className={c.numeric ? 'num' : ''}>{c.label}</th>)}</tr></thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={row.id ?? `${row.product_id}-${row.location_id}-${i}`}>
              {columns.map((c) => <td key={c.key} data-label={c.label} className={c.numeric ? 'num' : ''}>{c.render ? c.render(row) : row[c.key] ?? '—'}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function Pager({ data, page, setPage }) {
  if (!data || data.total <= data.size) return null
  const pages = Math.ceil(data.total / data.size)
  return (
    <div className="mt-3 flex items-center gap-3 text-sm">
      <button className="btn-light" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
      <span>Page {page} of {pages}</span>
      <button className="btn-light" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
    </div>
  )
}

export const qty = (v) => Number(v).toLocaleString('en-IN', { maximumFractionDigits: 4 })
export const when = (v) => (v ? new Date(v).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : '—')
export const words = (s) => s.charAt(0).toUpperCase() + s.slice(1).replaceAll('_', ' ')

/** Stock coming in is green with a plus, going out is red with a minus. */
export const change = (v) => (
  <span className={`font-semibold ${Number(v) < 0 ? 'text-out' : 'text-in'}`}>{Number(v) < 0 ? '−' : '+'}{qty(Math.abs(v))}</span>
)

const TONES = {
  wait: ['draft', 'counting', 'submitted', 'in_transit', 'partially_received', 'confirmed', 'partially_dispatched', 'pending', 'low_stock'],
  done: ['approved', 'received', 'dispatched', 'active', 'in_stock'],
  bad: ['out_of_stock'],
}
/** A location is only clear together with its warehouse: every warehouse has a "Main location". */
export const place = (warehouse, location) => `${warehouse} / ${location}`
export const status = (s) => {
  const tone = Object.keys(TONES).find((name) => TONES[name].includes(s)) ?? 'off'
  return <span className={`badge badge-${tone}`}>{words(s)}</span>
}
