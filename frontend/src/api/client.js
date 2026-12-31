const BASE = import.meta.env.VITE_API_URL || ''
const KEY = 'waremind.token'

export const token = {
  get: () => { try { return localStorage.getItem(KEY) } catch { return null } },
  set: (v) => { try { v ? localStorage.setItem(KEY, v) : localStorage.removeItem(KEY) } catch { /* storage blocked */ } },
}

export const newKey = () => crypto.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(36).slice(2)}`

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status }
}

export async function api(path, { body, key, method = body ? 'POST' : 'GET' } = {}) {
  const headers = {}
  const sentWith = token.get()
  if (sentWith) headers.Authorization = `Bearer ${sentWith}`
  if (body) headers['Content-Type'] = 'application/json'
  if (key) headers['Idempotency-Key'] = key
  let res
  try {
    res = await fetch(`${BASE}/api${path}`, { method, headers, body: body && JSON.stringify(body), signal: AbortSignal.timeout(15000) })
  } catch {
    throw new ApiError('Cannot reach the server. Press the button again to retry safely.', 0)
  }
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    // A late reply to a request sent with an older token (just after a password change) must not sign out.
    if (res.status === 401 && !path.startsWith('/auth/login') && sentWith === token.get()) window.dispatchEvent(new Event('waremind:logout'))
    const detail = Array.isArray(data?.detail) ? data.detail.map((d) => `${d.loc.at(-1)}: ${d.msg}`).join('; ') : data?.detail
    throw new ApiError(detail || `Request failed (${res.status})`, res.status)
  }
  return data
}

/** Downloads a file that needs the sign-in token, which a plain link cannot send. */
export async function download(path, filename) {
  let res
  try {
    res = await fetch(`${BASE}/api${path}`, { headers: { Authorization: `Bearer ${token.get()}` }, signal: AbortSignal.timeout(60000) })
  } catch {
    throw new ApiError('Cannot reach the server. Try again.', 0)
  }
  if (!res.ok) throw new ApiError(`Download failed (${res.status})`, res.status)
  const link = Object.assign(document.createElement('a'), { href: URL.createObjectURL(await res.blob()), download: filename })
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}

export const qs = (params) => {
  const s = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null)).toString()
  return s ? `?${s}` : ''
}
