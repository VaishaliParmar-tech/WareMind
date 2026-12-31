import { FilterBar } from '../components/Filters'
import { useFiltered } from '../components/useList'
import { DataTable, Pager, qty } from '../components/ui'
import { useStockFilters } from './stockFilters'

const COLUMNS = [
  { key: 'sku', label: 'SKU' }, { key: 'product', label: 'Product' }, { key: 'warehouse', label: 'Warehouse' },
  { key: 'location', label: 'Location' },
  { key: 'on_hand', label: 'On hand', numeric: true, render: (r) => `${qty(r.on_hand)} ${r.unit}` },
  { key: 'reserved', label: 'Reserved', numeric: true, render: (r) => qty(r.reserved) },
  { key: 'available', label: 'Free to use', numeric: true, render: (r) => <b>{qty(r.available)}</b> },
]

export default function StockByLocation({ filters }) {
  const query = useFiltered('/stock', filters)
  const fields = useStockFilters(filters.values)
  return (
    <>
      <FilterBar filters={filters} fields={fields} />
      <DataTable query={query} empty="No stock matches. Clear the filters or receive stock first." columns={COLUMNS} />
      <Pager data={query.data} page={filters.page} setPage={filters.setPage} />
    </>
  )
}
