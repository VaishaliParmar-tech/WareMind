import { qs } from '../api/client'
import { useDebounced, useGet, useLookups, usePost } from '../api/hooks'
import { FilterBar, useFilters } from '../components/Filters'
import { AskText, DataTable, Highlights, PageHeader, Pager, qty, words } from '../components/ui'
import { useAuth } from '../features/auth'
import { byAndReason, movementColumns } from '../features/movementColumns'
import { placeFields } from '../features/placeFilters'

const TYPES = ['opening', 'receipt', 'dispatch', 'transfer_out', 'transfer_in', 'customer_return', 'supplier_return', 'damage', 'expiry', 'loss', 'count_adjustment', 'reversal']

export default function Movements() {
  const { can } = useAuth()
  const filters = useFilters()
  const { page, setPage } = filters
  const { search = '', movement_type, warehouse_id, location_id, from, to } = filters.values
  // Dates are whole days in the user's own time zone.
  const day = (d, time) => (d ? new Date(`${d}T${time}`).toISOString() : '')
  const q = useGet(`/movements${qs({ search: useDebounced(search), movement_type, warehouse_id, location_id, start: day(from, '00:00:00'), end: day(to, '23:59:59.999'), page })}`)
  const lookups = useLookups().data
  const reverse = usePost()
  return (
    <>
      <PageHeader title="History" note="Entries are never edited. To fix a mistake, reverse it." />
      <Highlights page="movements" />
      <FilterBar filters={filters} fields={[
        { key: 'search', type: 'search', label: 'Search product' },
        { key: 'movement_type', type: 'select', label: 'Type', options: TYPES.map((t) => [t, words(t)]) },
        ...placeFields(lookups?.warehouses ?? [], lookups?.locations ?? [], warehouse_id),
        { key: 'from', type: 'date', label: 'From' }, { key: 'to', type: 'date', label: 'To' }]} />
      <DataTable query={q} empty="No entry matches." columns={[
        ...movementColumns,
        { key: 'balance_after', label: 'Balance', numeric: true, render: (r) => qty(r.balance_after) },
        ...byAndReason,
        { key: 'undo', label: '', render: (r) => (can('stock.adjust') && !['reversal', 'transfer_ship', 'transfer_receive', 'count_adjustment'].includes(r.transaction_type)
          ? <AskText button="Reverse" label="Reason for reversing" submit="Reverse entry" disabled={reverse.isPending}
              onSubmit={(reason) => reverse.mutate({ path: `/transactions/${r.transaction_id}/reverse`, body: { reason }, notify: true, message: 'Entry reversed.' })} /> : null) }]} />
      <Pager data={q.data} page={page} setPage={setPage} />
    </>
  )
}
