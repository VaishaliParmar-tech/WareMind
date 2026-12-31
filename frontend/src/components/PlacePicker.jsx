import { Field } from './ui'

/** Choose a warehouse, then a location inside it. `value` is a location id; `locations` come from activeLocations(). */
export default function PlacePicker({ locations, value, onChange, prefix = '' }) {
  const label = (word) => (prefix ? `${prefix} ${word}` : word.charAt(0).toUpperCase() + word.slice(1))
  const warehouseId = locations.find((l) => String(l.id) === String(value))?.warehouse_id ?? ''
  const warehouses = [...new Map(locations.map((l) => [l.warehouse_id, l.warehouse])).entries()]
  // Picking a warehouse fills in its main location, so one choice is often enough.
  const pickWarehouse = (id) => {
    const inside = locations.filter((l) => l.warehouse_id === Number(id))
    onChange(String((inside.find((l) => l.is_main) ?? inside[0])?.id ?? ''))
  }
  return (
    <>
      <Field label={label('warehouse')}>
        <select className="input" required value={warehouseId} onChange={(e) => pickWarehouse(e.target.value)}>
          <option value="">Choose a warehouse…</option>
          {warehouses.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
        </select>
      </Field>
      <Field label={label('location')}>
        <select className="input" required disabled={!warehouseId} value={value} onChange={(e) => onChange(e.target.value)}>
          {!warehouseId && <option value="">Choose a warehouse first</option>}
          {locations.filter((l) => l.warehouse_id === warehouseId).map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
        </select>
      </Field>
    </>
  )
}
