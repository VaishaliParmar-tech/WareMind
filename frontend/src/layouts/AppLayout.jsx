import { Suspense, useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../features/auth'
import { Loading } from '../components/scenes'
import GlobalSearch from '../features/GlobalSearch'
import Notifications from './Notifications'
import { pages } from '../routes'
import CustomizeMenu from './CustomizeMenu'
import ModeToggle from './ModeToggle'
import Sidebar from './Sidebar'
import UserMenu from './UserMenu'

export default function AppLayout() {
  const { can } = useAuth()
  const [customising, setCustomising] = useState(false)
  const { pathname, search } = useLocation()
  const allowed = pages.filter((p) => can(p.permission))
  return (
    <div className="min-h-screen md:flex">
      <Sidebar pages={allowed} customise={() => setCustomising(true)} />
      <div className="min-w-0 flex-1">
        <header className="flex items-center gap-4 border-b border-rule bg-card px-4 py-3 md:px-8">
          <GlobalSearch />
          <div className="ml-auto flex items-center gap-2">
            <ModeToggle />
            <Notifications />
            <UserMenu />
          </div>
        </header>
        <main className="p-4 md:px-8 md:py-6">
          <div key={pathname} className="page-in mx-auto max-w-6xl">
            {/* Keyed on the address so links from search start the screen fresh. */}
            <Suspense fallback={<Loading />}><Outlet key={pathname + search} /></Suspense>
          </div>
        </main>
      </div>
      {customising && <CustomizeMenu pages={allowed} close={() => setCustomising(false)} />}
    </div>
  )
}
