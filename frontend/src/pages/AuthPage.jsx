import { useState } from 'react'
import { ArrowRightLeft, ClipboardCheck, Eye, EyeOff, Warehouse } from 'lucide-react'
import { api } from '../api/client'
import { Conveyor } from '../components/scenes'
import { ErrorText, Field } from '../components/ui'
import { useAuth } from '../features/auth'
import '../features/prefs'

const POINTS = [[Warehouse, 'See what is stored in every location'], [ArrowRightLeft, 'Move stock between warehouses without losing track'],
  [ClipboardCheck, 'Count, compare and correct with a full history']]

/** The left half: what the product does, with the working conveyor. */
function Intro() {
  return (
    <section className="flex flex-col justify-between gap-8 bg-side p-6 text-white lg:p-12">
      <p className="font-head text-3xl font-semibold">Ware<span className="text-signal">Mind</span></p>
      <div>
        <h1 className="max-w-lg text-4xl leading-tight lg:text-5xl">Your warehouse, clear at a glance.</h1>
        <ul className="mt-6 hidden space-y-3 text-lg sm:block">
          {POINTS.map(([Icon, text]) => (
            <li key={text} className="flex items-center gap-3"><span className="grid size-9 place-items-center rounded-lg bg-white/10 text-signal"><Icon size={19} aria-hidden="true" /></span>{text}</li>
          ))}
        </ul>
      </div>
      <div className="hidden justify-center sm:flex"><Conveyor /></div>
    </section>
  )
}

export default function AuthPage() {
  const { signIn } = useAuth()
  const [view, setView] = useState('login') // 'login' | 'register' | 'forgot'
  const register = view === 'register'
  const forgot = view === 'forgot'
  const [show, setShow] = useState(false)
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const mode = (value) => { setView(value); setError(null); setPassword(''); setConfirm('') }
  const submit = async (e) => {
    e.preventDefault()
    if (view !== 'login' && password !== confirm) return setError(new Error('The two passwords do not match.'))
    setBusy(true); setError(null)
    try {
      const body = Object.fromEntries(new FormData(e.currentTarget))
      signIn(await api({ login: '/auth/login', register: '/auth/register', forgot: '/auth/reset-password' }[view], { body }))
    } catch (err) { setError(err) } finally { setBusy(false) }
  }
  const tab = (value, label) => (
    <button type="button" aria-pressed={view === value} onClick={() => mode(value)}
      className={`flex-1 rounded-lg py-2 font-semibold transition ${view === value ? 'bg-side text-white shadow' : 'text-muted hover:text-ink'}`}>{label}</button>
  )
  return (
    <main className="min-h-screen lg:grid lg:grid-cols-[1.15fr_1fr]">
      <Intro />
      <section className="flex items-center justify-center p-5 sm:p-10">
        <div className="w-full max-w-md rounded-xl border border-rule bg-card p-6 shadow-lg sm:p-8">
          <div className="mb-6 flex gap-1 rounded-lg bg-tint p-1">{tab('login', 'Log in')}{tab('register', 'Create account')}</div>
          <h2 className="text-2xl">{register ? 'Set up your company' : forgot ? 'Reset your password' : 'Welcome back'}</h2>
          <p className="mb-5 text-muted">{register ? 'You will be the admin and can add your team later.' : forgot ? 'Enter the recovery code you saved. No code? Ask your admin to reset your password.' : 'Log in to see your stock.'}</p>
          <form onSubmit={submit} className="space-y-4">
            {register && <Field label="Company name"><input className="input" name="organization_name" required /></Field>}
            {register && <Field label="Your name"><input className="input" name="full_name" required autoComplete="name" /></Field>}
            <Field label="Email"><input className="input" name="email" type="email" required autoComplete="email" /></Field>
            {forgot && <Field label="Recovery code"><input className="input" name="code" required maxLength={40} autoComplete="off" autoCapitalize="characters" /></Field>}
            <div className="relative">
              <Field label={forgot ? 'New password' : 'Password'}>
                <input className="input pr-11" name={forgot ? 'new_password' : 'password'} type={show ? 'text' : 'password'} required minLength={view === 'login' ? 1 : 8} maxLength={72}
                  autoComplete={view === 'login' ? 'current-password' : 'new-password'} value={password} onChange={(e) => setPassword(e.target.value)} />
              </Field>
              <button type="button" className="absolute right-1 bottom-0.5 grid size-10 place-items-center text-muted" aria-label={show ? 'Hide password' : 'Show password'} onClick={() => setShow(!show)}>
                {show ? <EyeOff size={18} /> : <Eye size={18} />}</button>
            </div>
            {view !== 'login' && <p className={`-mt-2 text-sm ${password.length >= 8 ? 'text-in' : 'text-muted'}`}>At least 8 characters</p>}
            {view !== 'login' && <Field label="Confirm password"><input className="input" type={show ? 'text' : 'password'} required autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} /></Field>}
            <ErrorText error={error} />
            <button className="btn w-full py-2.5" disabled={busy}>{busy ? 'Please wait…' : register ? 'Create my account' : forgot ? 'Set new password' : 'Log in to WareMind'}</button>
            {!register && <button type="button" className="link block w-full text-center text-sm" onClick={() => mode(forgot ? 'login' : 'forgot')}>{forgot ? 'Back to log in' : 'Forgot password?'}</button>}
          </form>
        </div>
      </section>
    </main>
  )
}
