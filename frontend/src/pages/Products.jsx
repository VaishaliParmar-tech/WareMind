import { Link, Route, Routes } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { useLookups } from '../api/hooks'
import { FilterBar } from '../components/Filters'
import RowActions from '../components/RowActions'
import { DataTable, Disclosure, Highlights, PageHeader, Pager, qty, status, Toolbar } from '../components/ui'
import { useList } from '../components/useList'
import { useAuth } from '../features/auth'
import ImportProducts from '../features/ImportProducts'
import { EditProduct, NewProduct } from '../features/ProductForm'

const columns = (manage) => [
  { key: 'sku', label: 'SKU' }, { key: 'name', label: 'Name' }, { key: 'category', label: 'Category' },
  { key: 'unit', label: 'Unit' }, { key: 'reorder_point', label: 'Reorder at', numeric: true, render: (r) => qty(r.reorder_point) },
  { key: 'space_per_unit', label: 'Space per unit', numeric: true, render: (r) => qty(r.space_per_unit) },
  { key: 'is_active', label: 'Status', render: (r) => status(r.is_active ? 'active' : 'inactive') },
  ...(manage ? [{ key: 'actions', label: '', render: (r) => <RowActions row={r} path="/products" editTo={`${r.id}/edit`} /> }] : []),
]

/** Four figures, then the buttons, then the list. */
function ProductList() {
  const manage = useAuth().can('catalog.manage')
  const { filters, query: q } = useList('/products')
  const { page, setPage } = filters
  const categories = useLookups().data?.categories ?? []
  return (
    <>
      <PageHeader title="Products" />
      <Highlights page="products" />
      {manage && <Toolbar>
        <Link className="btn mb-4" to="new"><Plus size={17} aria-hidden="true" />Add product</Link>
        <Disclosure title="Import from CSV"><ImportProducts /></Disclosure>
      </Toolbar>}
      <FilterBar filters={filters} fields={[
        { key: 'search', type: 'search', label: 'Search name, SKU, barcode' },
        { key: 'category_id', type: 'select', label: 'Category', options: categories.map((c) => [c.id, c.name]) },
        { key: 'active', type: 'select', label: 'Status', options: [['true', 'Active'], ['false', 'Inactive']] }]} />
      <DataTable query={q} empty="Nothing to show. Add one, or clear the filters." columns={columns(manage)} />
      <Pager data={q.data} page={page} setPage={setPage} />
    </>
  )
}

export default function Products() {
  const manage = useAuth().can('catalog.manage')
  return (
    <Routes>
      <Route index element={<ProductList />} />
      {manage && <>
        <Route path="new" element={<NewProduct />} />
        <Route path=":id/edit" element={<EditProduct />} />
      </>}
    </Routes>
  )
}
