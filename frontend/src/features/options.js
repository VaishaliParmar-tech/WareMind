/** Only places that can still receive stock: active location inside an active warehouse. The default comes first. */
export function activeLocations(lookups, warehouseId) {
  if (!lookups) return []
  const found = lookups.locations.flatMap((l) => {
    const w = lookups.warehouses.find((x) => x.id === l.warehouse_id)
    return l.is_active && w?.is_active && (!warehouseId || w.id === warehouseId) ? [{ ...l, isDefault: w.is_default, warehouse: w.name, label: `${w.name} / ${l.name}` }] : []
  })
  return found.sort((a, b) => b.isDefault - a.isDefault)
}

/** What forms fill in until the user chooses something else. Empty string while lists are loading. */
export const defaultWarehouse = (lookups) => String(lookups?.warehouses.find((w) => w.is_default)?.id ?? '')
export const defaultLocation = (lookups, warehouseId) => String(activeLocations(lookups, warehouseId).find((l) => l.isDefault)?.id ?? '')

/** Where a product is usually kept, if that place is still in use. */
export function usualLocation(lookups, productId) {
  const id = lookups?.products.find((p) => p.id === Number(productId))?.location_id
  return activeLocations(lookups).some((l) => l.id === id) ? String(id) : null
}
