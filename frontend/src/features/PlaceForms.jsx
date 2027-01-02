import { Link, Navigate, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { Fields } from '../components/CreateForm'
import { PageHeader, qty } from '../components/ui'
import { usePlaces } from './places'

const plain = (value) => (value == null ? value : Number(value))
const text = { name: 'name', label: 'Name' }
const address = { name: 'address', label: 'Address', optional: true }
const code = { name: 'code', label: 'Code' }
/** The code the server would make if the box is left empty. */
const nextCode = (prefix, rows) => prefix + (Math.max(0, ...rows.map((r) => Number(new RegExp(`^${prefix}(\\d+)$`).exec(r.code)?.[1] ?? 0))) + 1)

/** A whole page for one form. Saving goes back to the list. */
function FormPage({ title, note, back, backLabel, done, children, ...form }) {
  const navigate = useNavigate()
  return (
    <>
      <Link className="link mb-3 inline-flex items-center gap-1 text-sm" to={back}><ArrowLeft size={15} aria-hidden="true" />{backLabel}</Link>
      <PageHeader title={title} note={note} />
      <div className="box max-w-3xl space-y-4 p-4">
        {children}
        <Fields {...form} onDone={(saved) => navigate(done(saved))} />
      </div>
    </>
  )
}

export function NewWarehouse() {
  const { warehouses } = usePlaces()
  return (
    <FormPage title="Add warehouse" note="Leave the code empty to have it made for you." back="/warehouses" backLabel="Back to warehouses"
      done={(saved) => `/warehouses/${saved.id}`} path="/warehouses"
      fields={[text, { ...code, optional: true, placeholder: nextCode('WH-', warehouses) }, { name: 'capacity', label: 'Total capacity', type: 'number' }, address]} />
  )
}

export function NewLocation() {
  const { warehouses, locations, spare } = usePlaces()
  const own = warehouses.filter((w) => w.is_active && !w.is_default) // the default one cannot get more locations
  /** Only the chosen warehouse's free space is shown. */
  const hint = ({ warehouse_id: id }) => {
    const w = own.find((x) => x.id === Number(id))
    if (!w) return null
    const next = nextCode('LOC-', locations.filter((l) => l.warehouse_id === w.id))
    return <p className="text-sm text-muted">{w.capacity != null && `A new location in ${w.name} can take up to ${qty(spare(w))}. `}An empty code becomes {next}.</p>
  }
  return (
    <FormPage title="Add location" note="Leave the code empty to have it made for you." back="/warehouses/locations" backLabel="Back to locations"
      done={(saved) => `/warehouses/locations/${saved.id}`} path="/locations" hint={hint}
      fields={[{ name: 'warehouse_id', label: 'Warehouse', options: own.map((w) => [w.id, w.name]) },
        text, { ...code, optional: true }, { name: 'capacity', label: 'Capacity', type: 'number' }]}>
      {own.length === 0 && <p>Add a warehouse first.</p>}
    </FormPage>
  )
}

export function EditWarehouse() {
  const id = Number(useParams().id)
  const { loading, warehouses } = usePlaces()
  const row = warehouses.find((w) => w.id === id)
  if (!row) return loading ? <p className="text-muted">Loading…</p> : <Navigate to="/warehouses" replace />
  return (
    <FormPage title={`Edit ${row.name}`} back={`/warehouses/${id}`} backLabel="Back" done={() => `/warehouses/${id}`}
      path={`/warehouses/${id}`} method="PATCH" initial={{ ...row, capacity: plain(row.capacity) }}
      fields={[text, code, { name: 'capacity', label: 'Total capacity', type: 'number', optional: row.capacity == null }, address]} />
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
    <FormPage title={`Edit ${row.name}`} note={home.name} back={`/warehouses/locations/${id}`} backLabel="Back" done={() => `/warehouses/locations/${id}`}
      path={`/locations/${id}`} method="PATCH" initial={{ ...row, capacity: plain(row.capacity) }}
      fields={sized ? [text, code, { name: 'capacity', label: 'Capacity', type: 'number' }] : [text, code]}>
      {row.is_main && home.capacity != null && <p className="text-sm text-muted">To change the main location&apos;s space, edit the warehouse&apos;s total capacity.</p>}
    </FormPage>
  )
}
