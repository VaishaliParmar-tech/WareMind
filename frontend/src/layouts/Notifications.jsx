import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bell } from 'lucide-react'
import { useGet } from '../api/hooks'

/** What is waiting for you. Refreshes after you save something and when you come back to the tab; no polling. */
export default function Notifications() {
  const { data } = useGet('/notifications', { staleTime: 30_000, refetchOnWindowFocus: true })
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
  const kinds = data?.length ?? 0
  return (
    <div ref={box} className="relative">
      <button type="button" aria-expanded={open} aria-label={`Notifications: ${kinds}`} title="Notifications" onClick={() => setOpen(!open)}
        className="relative grid size-10 place-items-center rounded-full hover:bg-tint">
        <Bell size={20} aria-hidden="true" />
        {kinds > 0 && <span className="pop absolute top-0 right-0 grid size-5 place-items-center rounded-full bg-out-solid text-xs font-semibold text-white" aria-hidden="true">{kinds}</span>}
      </button>
      {open && (
        <div className="pop box fixed top-16 right-3 left-3 z-20 py-1 shadow-xl sm:absolute sm:top-full sm:right-0 sm:left-auto sm:mt-2 sm:w-80">
          {data?.map((n) => (
            <Link key={n.label} to={n.to} onClick={() => setOpen(false)} className="flex items-center gap-3 px-4 py-2.5 hover:bg-tint">
              <b className="w-8 text-right font-head text-2xl text-heading">{n.count}</b><span>{n.label}</span>
            </Link>
          ))}
          {!kinds && <p className="px-4 py-3 text-muted">{data ? 'Nothing is waiting for you.' : 'Loading…'}</p>}
        </div>
      )}
    </div>
  )
}
