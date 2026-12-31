import { Moon, Sun } from 'lucide-react'
import { setPrefs, usePrefs } from '../features/prefs'

export default function ModeToggle() {
  const { dark } = usePrefs()
  const label = dark ? 'Switch to light mode' : 'Switch to dark mode'
  return (
    <button type="button" className="grid size-10 place-items-center rounded-full transition hover:bg-tint" aria-label={label} title={label}
      onClick={() => setPrefs({ dark: !dark })}>
      {dark ? <Sun size={20} aria-hidden="true" /> : <Moon size={20} aria-hidden="true" />}
    </button>
  )
}
