import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { MapPin, Package, Search, ArrowRight } from 'lucide-react'
import { useGet } from '../api/hooks'
import { pages } from '../routes'
import { useAuth } from './auth'

/** One box to jump to a product, a location or a screen. Uses the cached lookups, so typing sends nothing. */
export default function GlobalSearch() {
  const { can } = useAuth()
  const go = useNavigate()
  const input = useRef(null)
  const [text, setText] = useState('')
  const [open, setOpen] = useState(false)
  const [at, setAt] = useState(0)
  const { data } = useGet('/lookups', { staleTime: 5 * 60_000, enabled: open })

  useEffect(() => {
    const slash = (e) => {
      if (e.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) { e.preventDefault(); input.current.focus() }
    }
    window.addEventListener('keydown', slash)
    return () => window.removeEventListener('keydown', slash)
  }, [])

  const q = text.trim().toLowerCase()
  const has = (...words) => words.some((w) => w.toLowerCase().includes(q))
  const results = !q ? [] : [
    ...(data?.products ?? []).filter((p) => has(p.name, p.sku, p.barcode ?? '')).slice(0, 5)
      .map((p) => ({ icon: Package, label: p.name, hint: p.sku, to: `/stock?search=${encodeURIComponent(p.sku)}` })),
    ...(data?.locations ?? []).filter((l) => has(l.name, l.code)).slice(0, 4)
      .map((l) => ({ icon: MapPin, label: l.name, hint: data.warehouses.find((w) => w.id === l.warehouse_id)?.name, to: `/warehouses/locations?location=${l.id}` })),
    ...pages.filter((p) => can(p.permission) && has(p.label)).map((p) => ({ icon: ArrowRight, label: p.label, hint: 'Screen', to: p.path })),
  ]

  const choose = (r) => { setText(''); setOpen(false); input.current.blur(); go(r.to) }
  const keys = (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setAt((at + 1) % Math.max(results.length, 1)) }
    if (e.key === 'ArrowUp') { e.preventDefault(); setAt((at - 1 + results.length) % Math.max(results.length, 1)) }
    if (e.key === 'Enter' && results[at]) choose(results[at])
    if (e.key === 'Escape') input.current.blur()
  }

  return (
    <div className="relative min-w-0 max-w-xl flex-1">
      <Search size={17} className="absolute top-1/2 left-3 -translate-y-1/2 text-muted" aria-hidden="true" />
      <input ref={input} className="input pl-10" role="combobox" aria-expanded={open && !!q} aria-controls="search-results"
        aria-label="Search everything" placeholder="Search" value={text}
        onChange={(e) => { setText(e.target.value); setAt(0); setOpen(true) }} onFocus={() => setOpen(true)} onBlur={() => setOpen(false)} onKeyDown={keys} />
      {open && q && (
        <ul id="search-results" role="listbox" className="absolute z-20 mt-1 w-full box shadow-lg">
          {results.map((r, i) => (
            <li key={r.to + r.label} role="option" aria-selected={i === at}>
              <button type="button" className={`flex w-full items-center gap-3 px-3 py-2 text-left ${i === at ? 'bg-tint' : ''}`}
                onMouseDown={(e) => e.preventDefault()} onMouseEnter={() => setAt(i)} onClick={() => choose(r)}>
                <r.icon size={16} className="text-heading" aria-hidden="true" />
                <span className="flex-1 font-medium">{r.label}</span><span className="text-sm text-muted">{r.hint}</span>
              </button>
            </li>
          ))}
          {!results.length && <li className="px-3 py-3 text-muted">{data ? 'No match. Try a name, SKU or barcode.' : 'Loading…'}</li>}
        </ul>
      )}
    </div>
  )
}
