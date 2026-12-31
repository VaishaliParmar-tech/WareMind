import { useEffect, useRef, useSyncExternalStore } from 'react'
import { AlertTriangle, CheckCircle2, X, XCircle } from 'lucide-react'

// One place for every pop-up message and "are you sure?" question.
let state = { toasts: [], question: null }
let nextId = 1
const listeners = new Set()
const set = (patch) => { state = { ...state, ...patch }; listeners.forEach((l) => l()) }
const subscribe = (l) => { listeners.add(l); return () => listeners.delete(l) }
const dismiss = (id) => set({ toasts: state.toasts.filter((t) => t.id !== id) })

export function toast(message, tone = 'success') {
  const id = nextId++
  set({ toasts: [...state.toasts.slice(-2), { id, message, tone }] })
  setTimeout(() => dismiss(id), tone === 'error' ? 8000 : 4000)
}

/** Resolves true if the person agrees. */
export const confirmAction = (question) => new Promise((resolve) => set({ question: { ...question, resolve } }))

function Question({ question }) {
  const keep = useRef(null)
  const answer = (value) => { set({ question: null }); question.resolve(value) }
  useEffect(() => { keep.current.focus() }, [])
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/50 p-4" onClick={() => answer(false)} onKeyDown={(e) => e.key === 'Escape' && answer(false)}>
      <div role="alertdialog" aria-modal="true" aria-labelledby="ask-title" className="pop w-full max-w-sm rounded-xl bg-card p-6 text-center shadow-2xl" onClick={(e) => e.stopPropagation()}>
        <span className={`mx-auto grid size-14 place-items-center rounded-full ${question.danger ? 'bg-out/10 text-out' : 'bg-tint text-heading'}`}><AlertTriangle size={28} aria-hidden="true" /></span>
        <h2 id="ask-title" className="mt-3">{question.title}</h2>
        {question.body && <p className="mt-1 text-muted">{question.body}</p>}
        <div className="mt-5 flex gap-2">
          <button ref={keep} type="button" className="btn-light flex-1" onClick={() => answer(false)}>Go back</button>
          <button type="button" className={`btn flex-1 ${question.danger ? 'btn-danger' : ''}`} onClick={() => answer(true)}>{question.action}</button>
        </div>
      </div>
    </div>
  )
}

export function Feedback() {
  const { toasts, question } = useSyncExternalStore(subscribe, () => state)
  return (
    <>
      <div className="fixed right-3 bottom-3 left-3 z-40 flex flex-col items-end gap-2 sm:left-auto">
        {toasts.map((t) => {
          const Icon = t.tone === 'error' ? XCircle : CheckCircle2
          return (
            <div key={t.id} role={t.tone === 'error' ? 'alert' : 'status'} className={`page-in flex w-full items-start gap-3 rounded-lg p-4 text-white shadow-xl sm:w-96 ${t.tone === 'error' ? 'bg-out-solid' : 'bg-in-solid'}`}>
              <Icon size={20} className="mt-0.5 shrink-0" aria-hidden="true" />
              <p className="flex-1 font-medium">{t.message}</p>
              <button type="button" aria-label="Dismiss message" onClick={() => dismiss(t.id)}><X size={18} /></button>
            </div>
          )
        })}
      </div>
      {question && <Question question={question} />}
    </>
  )
}
