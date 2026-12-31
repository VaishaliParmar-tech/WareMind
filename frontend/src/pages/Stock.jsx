import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useFilters } from '../components/Filters'
import { Highlights, PageHeader } from '../components/ui'
import StockByLocation from '../features/StockByLocation'
import StockReport from '../features/StockReport'

const VIEWS = [['product', 'By product'], ['location', 'By location']]

export default function Stock() {
  const [params] = useSearchParams()
  const [view, setView] = useState('product')
  // Both views share the filters, so switching keeps what you chose.
  const filters = useFilters(params.get('search') ? { search: params.get('search') } : {})
  const show = (value) => { setView(value); filters.setPage(1) }
  const pick = (status) => { filters.set('status', status); setView('product') }
  return (
    <>
      <PageHeader title="Stock" note="Free to use is what you can still promise: on hand minus reserved." />
      <Highlights page="stock" picked={filters.values.status} onPick={pick} />
      <div className="mb-3 flex gap-2" role="group" aria-label="Show stock">
        {VIEWS.map(([value, label]) => (
          <button key={value} type="button" aria-pressed={view === value} onClick={() => show(value)}
            className={view === value ? 'btn' : 'btn-light'}>{label}</button>
        ))}
      </div>
      {view === 'product' ? <StockReport filters={filters} /> : <StockByLocation filters={filters} />}
    </>
  )
}
