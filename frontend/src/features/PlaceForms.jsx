import { Link, Navigate, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { Fields } from '../components/CreateForm'
import { PageHeader, qty } from '../components/ui'
import { usePlaces } from './places'

const plain = (value) => (value == null ? value : Number(value))
const text = { name: 'name', label: 'Name' }
const address = { name: 'address', label: 'Address', optional: true }

/** A whole page for one form. Saving goes back to the list. */
function FormPage({ title, note, back, backLabel, children, ...form }) {
  const navigate = useNavigate()
  return (
    <>
      <Link className="link mb-3 inline-flex items-center gap-1 text-sm" to={back}><ArrowLeft size={15} aria-hidden="true" />{backLabel}</Link>
      <PageHeader title={title} note={note} />
      <div className="box max-w-3xl space-y-4 p-4">
        {children}
        <Fields {...form} onDone={() => navigate(back)} />
      </div>
    </>
  )
}

export function NewWarehouse() {
  return (
    <FormPage title="Add warehouse" note="The code (WH-1, WH-2 …) is made for you." back="/warehouses" backLabel="Back to warehouses"
      path="/warehouses" fields={[text, { name: 'capacity', label: 'Total capacity', type: 'number' }, address]} />
  )
}

export function NewLocation() {
  const { warehouses, spare } = usePlaces()
  const own = warehouses.filter((w) => w.is_active && !w.is_default) // the default one cannot get more locations
  return (
    <FormPage title="Add location" note="The code (LOC-1, LOC-2 …) is made for you." back="/warehouses/locations" backLabel="Back to locations"
      path="/locations" fields={[{ name: 'warehouse_id', label: 'Warehouse', options: own.map((w) => [w.id, w.name]) },
        text, { name: 'capacity', label: 'Capacity', type: 'number' }]}>
      {own.length === 0 && <p>Add a warehouse first.</p>}
      {own.filter((w) => w.capacity != null).map((w) => (
        <p key={w.id} className="text-sm text-muted">{w.name}: a new location can take up to {qty(spare(w))}.</p>))}
    </FormPage>
  )
}

export function EditWarehouse() {
  const id = Number(useParams().id)
  const { loading, warehouses } = usePlaces()
  const row = warehouses.find((w) => w.id === id)
  if (!row) return loading ? <p className="text-muted">Loading…</p> : <Navigate to="/warehouses" replace />
  return (
    <FormPage title={`Edit ${row.name}`} note={`Code ${row.code}`} back="/warehouses" backLabel="Back to warehouses"
      path={`/warehouses/${id}`} method="PATCH" initial={{ ...row, capacity: plain(row.capacity) }}
      fields={[text, { name: 'capacity', label: 'Total capacity', type: 'number', optional: row.capacity == null }, address]} />
  )
}

/** The main location's space follows the warehouse total, so it has none of its own. */
export function EditLocation() {
  const id = Number(useParams().id)
  const { loading, warehouses, locations } = usePlaces()
  const row = locations.find((l) => l.id === id)
  const home = warehouses.find((w) => w.id === row?.warehouse_id)
  if (!home) return loading ? <p className="text-muted">Loading…</p> : <Navigate to="/warehouses/locations" replace />
  const sized = home.capacity != null && !row.is_main
  return (
    <FormPage title={`Edit ${row.name}`} note={`${home.name}, code ${row.code}`} back="/warehouses/locations" backLabel="Back to locations"
      path={`/locations/${id}`} method="PATCH" initial={{ ...row, capacity: plain(row.capacity) }}
      fields={sized ? [text, { name: 'capacity', label: 'Capacity', type: 'number' }] : [text]}>
      {row.is_main && home.capacity != null && <p className="text-sm text-muted">To change the main location&apos;s space, edit the warehouse&apos;s total capacity.</p>}
    </FormPage>
  )
}
