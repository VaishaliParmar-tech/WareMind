import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'
import { toast } from '../features/feedback'
import { celebrate } from '../features/moments'
import { api, newKey } from './client'

/** Cached GET. Same key on two pages = one request. */
export const useGet = (path, options) =>
  useQuery({ queryKey: [path], queryFn: () => api(path), placeholderData: keepPreviousData, ...options })

export const useLookups = () => useGet('/lookups', { staleTime: 5 * 60_000 })

/**
 * POST with a stable idempotency key: retrying the same data reuses the key, so stock never posts twice.
 * After success the affected cached lists are marked stale; only what is on screen is fetched again.
 */
export function usePost(onDone) {
  const client = useQueryClient()
  const last = useRef({ sent: '', key: '' })
  return useMutation({
    mutationFn: ({ path, body, method = 'POST' }) => {
      const payload = body ?? (method === 'DELETE' ? undefined : {})
      const sent = JSON.stringify([method, path, payload])
      if (last.current.sent !== sent) last.current = { sent, key: newKey() }
      return api(path, { body: payload, key: last.current.key, method })
    },
    // Buttons in lists have no form to show the reason in, so they ask for a pop-up.
    onError: (error, { notify }) => notify && toast(error.message, 'error'),
    onSuccess: (data, { path, method, message }) => {
      toast(message ?? (method === 'DELETE' ? 'Deleted.' : method === 'PATCH' ? 'Changes saved.' : 'Saved.'))
      celebrate(path)
      last.current = { sent: '', key: '' }
      // First, so that a new sign-in token is in place before any list is fetched again.
      onDone?.(data)
      // Stock changes never change the form lists, so do not fetch those again.
      const stockOnly = /^\/(stock|transfers|transactions|writeoffs)/.test(path)
      client.invalidateQueries({ predicate: (q) => !(stockOnly && q.queryKey[0] === '/lookups') })
    },
  })
}

/** Wait until typing stops before searching, so one search = one request. */
export function useDebounced(value, ms = 350) {
  const [v, setV] = useState(value)
  useEffect(() => { const t = setTimeout(() => setV(value), ms); return () => clearTimeout(t) }, [value, ms])
  return v
}
