import { useSyncExternalStore } from 'react'

// Look-and-menu choices, kept in this browser only.
const KEY = 'waremind.prefs'
// Follows the computer's setting until the person picks light or dark themselves.
const systemDark = window.matchMedia('(prefers-color-scheme: dark)').matches
const DEFAULTS = { theme: 'forest', compact: false, hidden: [], closed: [], motion: true, dark: systemDark }
export const THEMES = [['forest', 'Teal', '#064e4a', '#f5b800'], ['ocean', 'Ocean', '#153b6b', '#35d6c8'], ['berry', 'Berry', '#4b2154', '#ff9466']]

const read = () => { try { return { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY)) } } catch { return DEFAULTS } }
let prefs = read()
const listeners = new Set()
const apply = () => {
  document.documentElement.dataset.theme = prefs.theme
  document.documentElement.dataset.mode = prefs.dark ? 'dark' : 'light'
  document.documentElement.dataset.motion = prefs.motion ? 'on' : 'off'
}
apply()

export function setPrefs(patch) {
  prefs = { ...prefs, ...patch }
  apply()
  try { localStorage.setItem(KEY, JSON.stringify(prefs)) } catch { /* storage blocked: lasts until reload */ }
  listeners.forEach((l) => l())
}

export const usePrefs = () => useSyncExternalStore((l) => { listeners.add(l); return () => listeners.delete(l) }, () => prefs)
