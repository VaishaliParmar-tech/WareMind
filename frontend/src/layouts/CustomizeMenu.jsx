import { X } from 'lucide-react'
import { setPrefs, THEMES, usePrefs } from '../features/prefs'

/** Theme and which screens appear in the menu. Hidden screens can still be found by search. */
export default function CustomizeMenu({ pages, close }) {
  const { theme, hidden, motion } = usePrefs()
  const toggle = (path) => setPrefs({ hidden: hidden.includes(path) ? hidden.filter((p) => p !== path) : [...hidden, path] })
  return (
    <div className="fixed inset-0 z-30 flex justify-end bg-black/50" onClick={close} onKeyDown={(e) => e.key === 'Escape' && close()}>
      <section role="dialog" aria-modal="true" aria-label="Customise menu" onClick={(e) => e.stopPropagation()}
        className="h-full w-80 max-w-full space-y-5 overflow-y-auto bg-card p-5 shadow-xl">
        <div className="flex items-center justify-between">
          <h2>Customise menu</h2>
          <button type="button" autoFocus className="btn-light" aria-label="Close" onClick={close}><X size={16} /></button>
        </div>
        <fieldset>
          <legend className="mb-2 font-semibold">Colour theme</legend>
          <div className="grid grid-cols-3 gap-2">
            {THEMES.map(([value, label, side, accent]) => (
              <button key={value} type="button" aria-pressed={theme === value} onClick={() => setPrefs({ theme: value })}
                className={`rounded-lg border-2 p-1 text-sm ${theme === value ? 'border-ink font-semibold' : 'border-rule'}`}>
                <span className="mb-1 flex h-8 overflow-hidden rounded"><span className="flex-1" style={{ background: side }} /><span className="w-1/3" style={{ background: accent }} /></span>
                {label}
              </button>
            ))}
          </div>
        </fieldset>
        <fieldset>
          <legend className="mb-2 font-semibold">Screens in the menu</legend>
          {pages.filter((p) => p.path !== '/').map((p) => (
            <label key={p.path} className="flex items-center gap-3 py-1">
              <input type="checkbox" className="size-4 accent-(--color-heading)" checked={!hidden.includes(p.path)} onChange={() => toggle(p.path)} />
              {p.label}
            </label>
          ))}
        </fieldset>
        <label className="flex items-center gap-3 font-semibold">
          <input type="checkbox" className="size-4 accent-(--color-heading)" checked={motion} onChange={() => setPrefs({ motion: !motion })} />
          Animations
        </label>
        <button type="button" className="link text-sm" onClick={() => setPrefs({ theme: 'forest', hidden: [], closed: [], compact: false, motion: true })}>Reset to default</button>
      </section>
    </div>
  )
}
