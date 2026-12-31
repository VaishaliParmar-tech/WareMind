import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ChevronDown, KeyRound, LogOut } from 'lucide-react'
import { useAuth } from '../features/auth'

/** Click your name for account actions. */
export default function UserMenu() {
  const { user, signOut } = useAuth()
  const [open, setOpen] = useState(false)
  const box = useRef(null)
  useEffect(() => {
    if (!open) return
    const away = (e) => !box.current.contains(e.target) && setOpen(false)
    const escape = (e) => e.key === 'Escape' && setOpen(false)
    document.addEventListener('pointerdown', away)
    document.addEventListener('keydown', escape)
    return () => { document.removeEventListener('pointerdown', away); document.removeEventListener('keydown', escape) }
  }, [open])
  const item = 'flex w-full items-center gap-3 px-4 py-2.5 text-left hover:bg-tint'
  return (
    <div ref={box} className="relative">
      <button type="button" aria-expanded={open} aria-label={`Account: ${user.full_name}`} onClick={() => setOpen(!open)}
        className="flex items-center gap-2 rounded-lg p-1 hover:bg-tint">
        <span className="grid size-10 place-items-center rounded-full bg-side font-semibold text-white" aria-hidden="true">{user.full_name[0]?.toUpperCase()}</span>
        <span className="hidden text-left leading-tight sm:block">
          <span className="block font-semibold">{user.full_name}</span>
          <span className="block text-sm text-muted">{user.roles.join(', ')}</span>
        </span>
        <ChevronDown size={16} className={`transition ${open ? 'rotate-180' : ''}`} aria-hidden="true" />
      </button>
      {open && (
        <div className="pop box absolute right-0 z-20 mt-2 w-56 py-1 shadow-xl">
          <p className="border-b border-rule px-4 py-2 text-sm text-muted break-all">{user.email}</p>
          <Link className={item} to="/account" onClick={() => setOpen(false)}><KeyRound size={17} aria-hidden="true" />Password and recovery</Link>
          <button type="button" className={`${item} text-out`} onClick={signOut}><LogOut size={17} aria-hidden="true" />Log out</button>
        </div>
      )}
    </div>
  )
}
