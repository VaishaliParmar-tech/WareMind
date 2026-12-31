import { Fields } from '../components/CreateForm'
import { Panel } from '../components/ui'

const plain = (value) => (value == null ? value : Number(value))

/** Which fields can be changed. The main location's space follows the warehouse total, so it has none of its own. */
function fieldsFor(warehouse, location) {
  const name = { name: 'name', label: 'Name' }
  if (!location) return [name,
    { name: 'capacity', label: 'Total capacity', type: 'number', optional: warehouse.capacity == null },
    { name: 'address', label: 'Address', optional: true }]
  const sized = warehouse.capacity != null && !location.is_main
  return sized ? [name, { name: 'capacity', label: 'Capacity', type: 'number' }] : [name]
}

/** One form to edit a warehouse, or one of its locations when `location` is given. */
export default function EditPlace({ warehouse, location, close }) {
  const row = location ?? warehouse
  return (
    <Panel scroll title={`Edit ${row.name}`} close={close}>
      <Fields path={`/${location ? 'locations' : 'warehouses'}/${row.id}`} method="PATCH" onDone={close}
        initial={{ ...row, capacity: plain(row.capacity) }} fields={fieldsFor(warehouse, location)} />
      {location?.is_main && warehouse.capacity != null && <p className="text-sm text-muted">To change the main location&apos;s space, edit the warehouse&apos;s total capacity.</p>}
    </Panel>
  )
}
