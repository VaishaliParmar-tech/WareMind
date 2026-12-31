/** The warehouse and location boxes shared by Stock, History, Reports and Dashboard.
 *  History keeps places that were switched off, so `locations` is whatever the screen should offer. */
export function placeFields(warehouses, locations, warehouseId) {
  const name = (id) => warehouses.find((w) => w.id === id)?.name
  const inside = locations.filter((l) => !warehouseId || l.warehouse_id === Number(warehouseId))
  return [
    { key: 'warehouse_id', type: 'select', label: 'Warehouse', resets: ['location_id'], options: warehouses.map((w) => [w.id, w.name]) },
    { key: 'location_id', type: 'select', label: 'Location', options: inside.map((l) => [l.id, l.label ?? `${name(l.warehouse_id)} / ${l.name}`]) },
  ]
}
