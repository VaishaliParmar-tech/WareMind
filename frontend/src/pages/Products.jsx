import { useState } from 'react'
import { FilterBar } from '../components/Filters'
import { useList } from '../components/useList'
import { useLookups } from '../api/hooks'
import CreateForm, { Fields } from '../components/CreateForm'
import ImportProducts from '../features/ImportProducts'
import RowActions from '../components/RowActions'
import { DataTable, Disclosure, Highlights, PageHeader, Pager, Panel, qty, status, Toolbar } from '../components/ui'
import { useAuth } from '../features/auth'

const details = (units) => [
  { name: 'name', label: 'Name' },
  { name: 'unit_id', label: 'Unit', options: units.map((u) => [u.id, u.name]) },
  { name: 'category', label: 'Category', optional: true }, { name: 'barcode', label: 'Barcode', optional: true },
  { name: 'reorder_point', label: 'Reorder at', type: 'number', optional: true },
  { name: 'unit_cost', label: 'Unit cost (₹)', type: 'number', optional: true },
  { name: 'space_per_unit', label: 'Space per unit (1 if blank)', type: 'number', optional: true },
]

export default function Products() {
  const { can } = useAuth()
  const { filters, query: q } = useList('/products')
  const { page, setPage } = filters
  const lookups = useLookups().data
  const units = lookups?.units ?? []
  const [editing, setEditing] = useState(null)
  return (
    <>
      <PageHeader title="Products" />
      <Highlights page="products" />
      {can('catalog.manage') && <Toolbar>
        <CreateForm title="Add product" path="/products" fields={[{ name: 'sku', label: 'SKU' }, ...details(units)]} />
        <Disclosure title="Import from CSV"><ImportProducts /></Disclosure>
      </Toolbar>}
      {editing && (
        <Panel title={`Edit ${editing.sku}`} close={() => setEditing(null)}>
          <Fields key={editing.id} path={`/products/${editing.id}`} method="PATCH" initial={editing} fields={details(units)} onDone={() => setEditing(null)} />
        </Panel>
      )}
      <FilterBar filters={filters} fields={[
        { key: 'search', type: 'search', label: 'Search name, SKU, barcode' },
        { key: 'category_id', type: 'select', label: 'Category', options: (lookups?.categories ?? []).map((c) => [c.id, c.name]) },
        { key: 'active', type: 'select', label: 'Status', options: [['true', 'Active'], ['false', 'Inactive']] }]} />
      <DataTable query={q} empty="Nothing to show. Add one, or clear the filters." columns={[
        { key: 'sku', label: 'SKU' }, { key: 'name', label: 'Name' }, { key: 'category', label: 'Category' },
        { key: 'unit', label: 'Unit' }, { key: 'reorder_point', label: 'Reorder at', numeric: true, render: (r) => qty(r.reorder_point) },
        { key: 'space_per_unit', label: 'Space per unit', numeric: true, render: (r) => qty(r.space_per_unit) },
        { key: 'is_active', label: 'Status', render: (r) => status(r.is_active ? 'active' : 'inactive') },
        ...(can('catalog.manage') ? [{ key: 'actions', label: '', render: (r) => <RowActions row={r} path="/products" onEdit={() => { setEditing(r); window.scrollTo(0, 0) }} /> }] : [])]} />
      <Pager data={q.data} page={page} setPage={setPage} />
    </>
  )
}
