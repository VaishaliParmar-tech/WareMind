import { SearchBox } from '../components/Filters'
import { useList } from '../components/useList'
import { DataTable, Highlights, PageHeader, Pager } from '../components/ui'
import { byAndReason, movementColumns } from './movementColumns'
import StockForm from './StockForm'

/** A form on top and the latest entries of the same kind underneath. */
export default function OperationPage({ title, note, highlights, actions, types, form, recent, children }) {
  const { filters, query } = useList('/movements', { movement_type: types })
  return (
    <>
      <PageHeader title={title} note={note}>{children}</PageHeader>
      <Highlights page={highlights} />
      <StockForm title={form} actions={actions} />
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2>{recent}</h2>
        <SearchBox placeholder="Search product" value={filters.values.search} onChange={(v) => filters.set('search', v)} />
      </div>
      <DataTable query={query} empty="No entries yet. Use the form above." columns={[...movementColumns, ...byAndReason]} />
      <Pager data={query.data} page={filters.page} setPage={filters.setPage} />
    </>
  )
}
