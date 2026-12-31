import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import './index.css'
import { AuthProvider, useAuth } from './features/auth'
import { Feedback } from './features/feedback'
import { Moments } from './features/moments'
import AppLayout from './layouts/AppLayout'
import Account from './pages/Account'
import AuthPage from './pages/AuthPage'
import { pages } from './routes'

// Keep data for 30 s, do not refetch on every tab switch, do not repeat requests the server refused.
const client = new QueryClient({
  defaultOptions: { queries: { staleTime: 30_000, refetchOnWindowFocus: false, retry: (n, e) => n < 1 && !(e.status >= 400 && e.status < 500) } },
})

function App() {
  const { user, ready, can } = useAuth()
  if (!ready) return <p className="p-6 text-muted">Loading…</p>
  if (!user) return <AuthPage />
  return (
    <Routes>
      <Route element={<AppLayout />}>
        {pages.filter((p) => can(p.permission)).map(({ path, Page }) => <Route key={path} path={path} element={<Page />} />)}
        <Route path="/account" element={<Account />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <QueryClientProvider client={client}>
      <BrowserRouter><AuthProvider><App /></AuthProvider></BrowserRouter>
      <Feedback />
      <Moments />
    </QueryClientProvider>
  </StrictMode>,
)
