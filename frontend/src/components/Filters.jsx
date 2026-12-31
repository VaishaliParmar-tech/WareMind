import { useState } from 'react'
import { Search as SearchIcon, X } from 'lucide-react'

/** Filter values plus page number; changing any filter goes back to page 1. */
export function useFilters(initial = {}) {
  const [values, setValues] = useState(initial)
  const [page, setPage] = useState(1)
  const set = (key, value) => { setValues((v) => ({ ...v, [key]: value })); setPage(1) }
  const clear = () => { setValues({}); setPage(1) }
  return { values, set, clear, page, setPage }
}

export function SearchBox({ value = '', onChange, placeholder }) {
  return (
    <label className="relative block w-full sm:w-64">
      <SearchIcon size={16} className="absolute top-1/2 left-3 -translate-y-1/2 text-muted" aria-hidden="true" />
      <input className="input pl-9" type="search" aria-label={placeholder} placeholder={placeholder} value={value} onChange={(e) => onChange(e.target.value)} />
    </label>
  )
}

/** fields: [{ key, label, type: 'search' | 'select' | 'date', options?: [[value, label]] }] */
export function FilterBar({ filters, fields }) {
  const { values, set, clear } = filters
  const active = Object.values(values).some((v) => v !== '' && v != null)
  return (
    <div className="mb-3 flex flex-wrap items-center gap-2" role="search">
      {fields.map((f) => {
        if (f.type === 'search') return <SearchBox key={f.key} placeholder={f.label} value={values[f.key]} onChange={(v) => set(f.key, v)} />
        if (f.type === 'date') {
          return (
            <label key={f.key} className="flex w-full items-center gap-2 text-sm text-muted sm:w-auto">{f.label}
              <input type="date" className="input text-ink sm:w-40" value={values[f.key] ?? ''} onChange={(e) => set(f.key, e.target.value)} />
            </label>
          )
        }
        return (
          <select key={f.key} aria-label={f.label} className="input w-full sm:w-48" value={values[f.key] ?? ''} onChange={(e) => { set(f.key, e.target.value); f.resets?.forEach((key) => set(key, '')) }}>
            <option value="">{f.label}: all</option>
            {f.options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        )
      })}
      {active && <button type="button" className="btn-light" onClick={clear}><X size={14} aria-hidden="true" />Clear filters</button>}
    </div>
  )
}
