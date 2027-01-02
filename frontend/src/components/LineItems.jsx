import { money, orderTotal } from './ui'
import ProductPicker from './ProductPicker'

export const blankLine = () => ({ product_id: '', quantity: '', unit_price: '' })
export const toItems = (lines) => lines.map((l) => ({ product_id: Number(l.product_id), quantity: l.quantity,
  ...(l.unit_price ? { unit_price: l.unit_price } : {}) }))
/** An existing order line, back in the shape the form edits. */
export const fromOrder = (l) => ({ product_id: String(l.product_id), quantity: String(Number(l.ordered)),
  unit_price: l.unit_price == null ? '' : String(Number(l.unit_price)) })

/** Product + quantity rows, shared by stock actions, purchases and sales.
 *  `price` adds an optional price box (its label); `suggestCost` fills it from the product's unit cost. */
export default function LineItems({ lines, setLines, products = [], price, suggestCost }) {
  const set = (i, patch) => setLines((now) => now.map((l, n) => (n === i ? { ...l, ...patch } : l)))
  const choose = (i, product_id) => {
    if (!suggestCost) return set(i, { product_id })
    const cost = products.find((p) => p.id === Number(product_id))?.unit_cost
    set(i, { product_id, unit_price: cost == null ? '' : String(Number(cost)) })
  }
  const total = price ? orderTotal(lines.map((l) => ({ ordered: l.quantity, unit_price: l.unit_price || null }))) : null
  return (
    <div className="space-y-2">
      {lines.map((line, i) => {
        const unit = products.find((p) => p.id === Number(line.product_id))?.unit
        return (
          <div key={i} className="flex flex-wrap items-center gap-2 sm:flex-nowrap">
            <div className="flex min-w-0 basis-full sm:flex-1 sm:basis-0">
              <ProductPicker products={products} value={line.product_id} onChange={(id) => choose(i, id)}
                taken={lines.filter((_, n) => n !== i).map((l) => Number(l.product_id))} />
            </div>
            <input aria-label="Quantity" className="input min-w-0 flex-1 text-right sm:w-24 sm:flex-none" required type="number" min="0.0001" step="any" placeholder="Qty"
              value={line.quantity} onChange={(e) => set(i, { quantity: e.target.value })} />
            {unit && <span className="w-9 text-sm text-muted">{unit}</span>}
            {price && <span className="text-muted" aria-hidden="true">Rs</span>}
            {price && <input aria-label={price} title={price} className="input min-w-0 flex-1 text-right sm:w-32 sm:flex-none" type="number" min="0" step="any" placeholder={price}
              value={line.unit_price} onChange={(e) => set(i, { unit_price: e.target.value })} />}
            {lines.length > 1 && <button type="button" aria-label="Remove line" className="btn-light" onClick={() => setLines(lines.filter((_, n) => n !== i))}>✕</button>}
          </div>
        )
      })}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button type="button" className="link text-sm" onClick={() => setLines([...lines, blankLine()])}>Add another product</button>
        {total != null && <span className="font-semibold">Order total {money(total)}</span>}
      </div>
    </div>
  )
}
