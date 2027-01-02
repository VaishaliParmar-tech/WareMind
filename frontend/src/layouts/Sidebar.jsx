import { useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { ChevronDown, Menu, PanelLeftClose, PanelLeftOpen, Settings2 } from 'lucide-react'
import { setPrefs, usePrefs } from '../features/prefs'

/** The side menu. `pages` are the ones this person may open. */
export default function Sidebar({ pages, customise }) {
  const { compact, hidden, closed } = usePrefs()
  const { pathname } = useLocation()
  const [open, setOpen] = useState(false)
  const shown = pages.filter((p) => !hidden.includes(p.path))
  const groups = [...new Set(shown.map((p) => p.group))]
  const label = compact ? 'md:sr-only' : ''
  const item = 'flex items-center gap-3 rounded-lg px-3 py-2 text-left'
  const iconButton = 'grid size-9 place-items-center rounded-lg text-white/75 transition hover:bg-white/10 hover:text-white'
  // A folded group still shows the screen you are on.
  const visible = (p) => compact || !closed.includes(p.group) || p.path === pathname
  const fold = (group) => setPrefs({ closed: closed.includes(group) ? closed.filter((g) => g !== group) : [...closed, group] })
  return (
      <aside className={`bg-side text-white md:shrink-0 ${compact ? 'md:w-16' : 'md:w-56'}`}>
        <div className="flex flex-col md:sticky md:top-0 md:h-screen md:overflow-y-auto">
          <div className={`flex items-center justify-between gap-2 px-4 py-4 ${compact ? 'md:justify-center md:px-2' : ''}`}>
            <Link to="/" className={`font-head text-2xl font-semibold ${compact ? 'md:hidden' : ''}`} aria-label="WareMind, go to dashboard">
              Ware<span className="text-signal">Mind</span>
            </Link>
            <button type="button" className={`${iconButton} hidden md:grid`} aria-label={compact ? 'Widen menu' : 'Narrow menu'} title={compact ? 'Widen menu' : 'Narrow menu'} onClick={() => setPrefs({ compact: !compact })}>
              {compact ? <PanelLeftOpen size={19} aria-hidden="true" /> : <PanelLeftClose size={19} aria-hidden="true" />}</button>
            <button type="button" className="rounded-lg border border-white/30 p-1.5 md:hidden" aria-label="Menu" aria-expanded={open} onClick={() => setOpen(!open)}><Menu size={20} /></button>
          </div>
          <div className={`${open ? 'flex' : 'hidden'} flex-1 flex-col px-2 pb-3 md:flex`}>
            <nav>
              {groups.map((group) => (
                <div key={group} className="mb-3">
                  {group && (
                    <button type="button" aria-expanded={!closed.includes(group)} onClick={() => fold(group)}
                      className={`flex min-h-10 w-full items-center justify-between rounded-lg px-3 text-sm text-white/70 hover:text-white md:min-h-8 ${compact ? 'md:hidden' : ''}`}>
                      {group}<ChevronDown size={15} className={`transition ${closed.includes(group) ? '-rotate-90' : ''}`} aria-hidden="true" />
                    </button>
                  )}
                  {shown.filter((p) => p.group === group && visible(p)).map((p) => {
                    const Icon = p.icon
                    return (
                      <NavLink key={p.path} to={p.path} end={p.path === '/'} title={compact ? p.label : undefined} onClick={() => setOpen(false)} className={({ isActive }) =>
                        `${item} transition-colors ${isActive ? 'bg-white/10 font-semibold text-white shadow-[inset_3px_0_0_var(--color-signal)] [&>svg]:text-signal' : 'text-white/80 hover:bg-white/5 hover:text-white'}`}>
                        <Icon size={18} aria-hidden="true" /><span className={label}>{p.label}</span>
                      </NavLink>
                    )
                  })}
                </div>
              ))}
            </nav>
            <div className={`mt-auto flex border-t border-white/15 pt-2 ${compact ? 'md:justify-center' : 'justify-end'}`}>
              <button type="button" className={iconButton} aria-label="Customise menu" title="Customise menu" onClick={() => { setOpen(false); customise() }}>
                <Settings2 size={19} aria-hidden="true" /></button>
            </div>
          </div>
        </div>
      </aside>
  )
}
