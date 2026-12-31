import { useState } from 'react'
import { Download } from 'lucide-react'
import { download, qs } from '../api/client'
import { FilterBar } from '../components/Filters'
import { useFiltered } from '../components/useList'
import { DataTable, money, Pager, qty, status as badge } from '../components/ui'
import { toast } from './feedback'
import { useStockFilters } from './stockFilters'

const COLUMNS = [
  { key: 'product', label: 'Product', render: (r) => <span><b>{r.product}</b><span className="block text-sm text-muted">{r.sku}</span></span> },
  { key: 'category', label: 'Category' },
  { key: 'unit_cost', label: 'Cost per unit', numeric: true, render: (r) => (r.unit_cost == null ? '—' : money(r.unit_cost)) },
  { key: 'on_hand', label: 'On hand', numeric: true, render: (r) => `${qty(r.on_hand)} ${r.unit}` },
  { key: 'available', label: 'Free to use', numeric: true, render: (r) => <b>{qty(r.available)}</b> },
  { key: 'value', label: 'Value', numeric: true, render: (r) => (r.value == null ? '—' : money(r.value)) },
  { key: 'status', label: 'Status', render: (r) => badge(r.status) },
]

/** The CSV holds every product, for the chosen warehouse. */
function Export({ warehouse }) {
  const [busy, setBusy] = useState(false)
  const get = async () => {
    setBusy(true)
    try {
      await download(`/reports/stock-summary${qs({ warehouse_id: warehouse })}`, 'stock-report.csv')
      toast('Stock report downloaded.')
    } catch (error) {
      toast(error.message, 'error')
    } finally {
      setBusy(false)
    }
  }
  return <button type="button" className="btn-light" disabled={busy} onClick={get}><Download size={16} aria-hidden="true" />{busy ? 'Preparing…' : 'Export'}</button>
}

export default function StockReport({ filters }) {
  const query = useFiltered('/stock/summary', filters)
  const fields = useStockFilters(filters.values)
  return (
    <>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <FilterBar filters={filters} fields={fields} />
        <Export warehouse={filters.values.warehouse_id} />
      </div>
      <DataTable query={query} empty="No product matches. Clear the filters or add products first." columns={COLUMNS} />
      <Pager data={query.data} page={filters.page} setPage={filters.setPage} />
    </>
  )
}
