import { useEffect, useId, useRef, useState } from 'react'

const name = (p) => `${p.name} (${p.sku})`

/** Type to find a product. Works from the cached product list, so typing sends nothing. */
export default function ProductPicker({ products, value, onChange, taken = [] }) {
  const id = useId()
  const input = useRef(null)
  const chosen = products.find((p) => p.id === Number(value))
  const [text, setText] = useState(null) // null means "not typing", show the chosen product
  const [at, setAt] = useState(0)
  const open = text !== null
  const q = (text ?? '').trim().toLowerCase()
  // A barcode scanner types the digits and presses Enter, so an exact barcode goes first.
  const exact = (p) => !!q && p.barcode?.toLowerCase() === q
  const matches = open
    ? products.filter((p) => p.is_active && !taken.includes(p.id) && `${name(p)} ${p.barcode ?? ''}`.toLowerCase().includes(q))
      .sort((a, b) => exact(b) - exact(a)).slice(0, 8)
    : []

  // The browser then blocks the form until a product from the list is chosen.
  useEffect(() => { input.current.setCustomValidity(chosen ? '' : 'Choose a product from the list') }, [chosen])

  const pick = (p) => { onChange(String(p.id)); setText(null) }
  const keys = (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); setText(text ?? ''); setAt(Math.min(at + 1, matches.length - 1)) }
    if (e.key === 'ArrowUp') { e.preventDefault(); setAt(Math.max(at - 1, 0)) }
    if (e.key === 'Enter' && open) { e.preventDefault(); if (matches[at]) pick(matches[at]) }
    if (e.key === 'Escape') setText(null)
  }

  return (
    <div className="relative min-w-0 flex-1">
      <input ref={input} className="input" role="combobox" aria-label="Product" aria-expanded={open} aria-controls={id} autoComplete="off"
        required placeholder="Name, SKU or barcode" value={text ?? (chosen ? name(chosen) : '')}
        onFocus={(e) => e.target.select()} onClick={() => { setText(''); setAt(0) }} onBlur={() => setText(null)} onKeyDown={keys}
        onChange={(e) => { setText(e.target.value); setAt(0); if (chosen) onChange('') }} />
      {open && (
        <ul id={id} role="listbox" className="box absolute z-20 mt-1 max-h-64 w-full overflow-y-auto shadow-lg">
          {matches.map((p, i) => (
            <li key={p.id} role="option" aria-selected={i === at}>
              <button type="button" className={`flex w-full justify-between gap-3 px-3 py-2 text-left ${i === at ? 'bg-tint' : ''}`}
                onMouseDown={(e) => e.preventDefault()} onMouseEnter={() => setAt(i)} onClick={() => pick(p)}>
                <span className="font-medium">{p.name}</span><span className="text-sm text-muted">{p.sku}</span>
              </button>
            </li>
          ))}
          {!matches.length && <li className="px-3 py-2 text-muted">No product matches.</li>}
        </ul>
      )}
    </div>
  )
}
