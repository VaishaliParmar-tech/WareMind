import { useLookups } from '../api/hooks'
import { activeLocations } from './options'
import { placeFields } from './placeFilters'

/** Search, warehouse, location and category: the same boxes on both stock views. */
export function useStockFilters(values) {
  const lookups = useLookups().data
  return [
    { key: 'search', type: 'search', label: 'Search name, SKU, barcode' },
    ...placeFields(lookups?.warehouses ?? [], activeLocations(lookups), values.warehouse_id),
    { key: 'category_id', type: 'select', label: 'Category', options: (lookups?.categories ?? []).map((c) => [c.id, c.name]) },
  ]
}
