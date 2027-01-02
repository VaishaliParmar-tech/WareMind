import { useGet, useLookups } from '../api/hooks'
import { round } from './SpaceUse'

/** Warehouses and locations with the space used in each, from two cached requests. */
export function usePlaces() {
  const q = useLookups()
  const summary = useGet('/locations/summary').data ?? []
  const used = (id) => Number(summary.find((s) => s.location_id === id)?.used ?? 0)
  const warehouses = [...(q.data?.warehouses ?? [])].sort((a, b) => b.is_default - a.is_default)
  const locations = q.data?.locations ?? []
  const of = (warehouse) => locations.filter((l) => l.warehouse_id === warehouse.id)
  const taken = (warehouse) => round(of(warehouse).reduce((sum, l) => sum + used(l.id), 0))
  /** Space a new location could take: the empty part of the main location. */
  const spare = (warehouse) => {
    const main = of(warehouse).find((l) => l.is_main)
    return main ? round(Math.max(0, Number(main.capacity) - used(main.id))) : null
  }
  /** Capacity set aside for added locations (everything outside the main one). */
  const allocated = (warehouse) => round(of(warehouse).reduce((sum, l) => sum + (l.is_main || !l.is_active ? 0 : Number(l.capacity ?? 0)), 0))
  return { loading: q.isPending, fetching: q.isFetching, warehouses, locations, used, taken, spare, allocated }
}
