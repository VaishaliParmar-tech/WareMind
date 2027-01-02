import { useState } from 'react'
import { Link, Navigate, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { useGet, useLookups, usePost } from '../api/hooks'
import PlacePicker from '../components/PlacePicker'
import { ErrorText, Field, PageHeader } from '../components/ui'
import { activeLocations, defaultLocation } from './options'

const BASIC = ['name', 'unit_id', 'category', 'barcode', 'reorder_point', 'unit_cost', 'space_per_unit']
const FIELDS = [
  ['name', 'Name'], ['unit_id', 'Unit'], ['category', 'Category (optional)'], ['barcode', 'Barcode (optional)'],
  ['reorder_point', 'Reorder at (optional)', 'number'], ['unit_cost', 'Unit cost (Rs, optional)', 'number'],
  ['space_per_unit', 'Space per unit (1 if blank)', 'number'],
]

function BasicInfo({ values, set, units, sku }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <Field label="SKU (made for you)"><input className="input" value={sku} readOnly disabled /></Field>
      {FIELDS.map(([name, label, type]) => {
        const props = { className: 'input', value: values[name], required: name === 'name' || name === 'unit_id', onChange: (e) => set(name, e.target.value) }
        return (
          <Field key={name} label={label}>
            {name === 'unit_id'
              ? <select {...props}><option value="">Select…</option>{units.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}</select>
              : <input {...props} type={type ?? 'text'} min={type ? 0 : undefined} step={type ? 'any' : undefined} />}
          </Field>
        )
      })}
    </div>
  )
}

/** Blank fields are left out when adding, and sent as empty when editing so they can be cleared. */
function bodyOf(values, location, editing) {
  const entries = BASIC.map((k) => [k, values[k] === '' ? null : values[k]]).filter(([, v]) => editing || v !== null)
  return { ...Object.fromEntries(entries), location_id: location ? Number(location) : null }
}

/** Add or edit a product on its own page, in two tabs. `row` is the product being edited. */
function ProductForm({ row }) {
  const { data: lookups } = useLookups()
  const navigate = useNavigate()
  const [tab, setTab] = useState('basic')
  const [values, setValues] = useState(() => Object.fromEntries(BASIC.map((k) => [k, row?.[k] ?? ''])))
  const [chosen, setChosen] = useState(row?.location_id ? String(row.location_id) : null)
  const location = chosen ?? defaultLocation(lookups)
  const next = useGet('/products/next-sku', { enabled: !row, staleTime: 0, gcTime: 0, placeholderData: undefined })
  const save = usePost(() => navigate('/products'))
  const submit = (e) => {
    e.preventDefault()
    save.mutate({ path: row ? `/products/${row.id}` : '/products', method: row ? 'PATCH' : 'POST', body: bodyOf(values, location, row) })
  }
  const tabButton = (id, label) => <button type="button" role="tab" aria-selected={tab === id} onClick={() => setTab(id)}>{label}</button>
  return (
    <form onSubmit={submit} onInvalidCapture={() => setTab('basic')} className="max-w-3xl">
      <div className="tabs" role="tablist" aria-label="Product details">{tabButton('basic', 'Basic info')}{tabButton('place', 'Warehouse')}</div>
      <div className="box space-y-4 p-4">
        <div hidden={tab !== 'basic'}><BasicInfo values={values} set={(k, v) => setValues({ ...values, [k]: v })} units={lookups?.units ?? []} sku={row?.sku ?? next.data?.sku ?? ''} /></div>
        <div hidden={tab !== 'place'} className="space-y-3">
          <p className="text-sm text-muted">Optional. Stock actions and transfers start from this place when you pick this product.</p>
          <div className="grid gap-3 sm:grid-cols-2"><PlacePicker locations={activeLocations(lookups)} value={location} onChange={setChosen} /></div>
        </div>
        <ErrorText error={save.error} />
        <button className="btn" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Save'}</button>
      </div>
    </form>
  )
}

function Frame({ title, note, children }) {
  return (
    <>
      <Link className="link mb-3 inline-flex items-center gap-1 text-sm" to="/products"><ArrowLeft size={15} aria-hidden="true" />Back to products</Link>
      <PageHeader title={title} note={note} />
      {children}
    </>
  )
}

export function NewProduct() {
  return <Frame title="Add product"><ProductForm /></Frame>
}

export function EditProduct() {
  const { id } = useParams()
  const q = useGet(`/products/${id}`, { placeholderData: undefined, staleTime: 0, gcTime: 0 })
  if (q.error) return <Navigate to="/products" replace />
  if (!q.data) return <p className="text-muted">Loading…</p>
  return <Frame title={`Edit ${q.data.name}`}><ProductForm row={q.data} /></Frame>
}
