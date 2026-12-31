import { qs } from '../api/client'
import { useDebounced, useGet } from '../api/hooks'
import { useFilters } from './Filters'

/** The request for a set of filters a screen already holds. */
export function useFiltered(path, filters) {
  const search = useDebounced(filters.values.search ?? '')
  return useGet(`${path}${qs({ ...filters.values, search, page: filters.page })}`)
}

/** A filtered, paged list. Returns the filters (for FilterBar and Pager) and the request. */
export function useList(path, initial) {
  const filters = useFilters(initial)
  return { filters, query: useFiltered(path, filters) }
}
