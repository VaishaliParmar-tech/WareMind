import { useQueryClient } from '@tanstack/react-query'
import { createContext, useContext, useEffect, useState } from 'react'
import { api, token } from '../api/client'

const AuthContext = createContext(null)
export const useAuth = () => useContext(AuthContext)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(!token.get())
  const client = useQueryClient()

  const signIn = (session) => { token.set(session.token); client.clear(); setUser(session.user) }
  const update = (changes) => setUser((now) => ({ ...now, ...changes }))
  const signOut = () => { token.set(null); setUser(null); client.clear() }
  const can = (permission) => !!user?.permissions.includes(permission)

  useEffect(() => {
    window.addEventListener('waremind:logout', signOut)
    if (token.get()) api('/auth/me').then(setUser).catch(() => {}).finally(() => setReady(true))
    return () => window.removeEventListener('waremind:logout', signOut)
  }, []) // eslint-disable-line

  return <AuthContext.Provider value={{ user, ready, signIn, signOut, can, update }}>{children}</AuthContext.Provider>
}
