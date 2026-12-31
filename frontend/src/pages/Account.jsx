import { useState } from 'react'
import { usePost } from '../api/hooks'
import { ErrorText, Field, PageHeader } from '../components/ui'
import { useAuth } from '../features/auth'

/** For a forgotten password. There is no email service, so the person keeps the code. */
function RecoveryCode() {
  const { user, update } = useAuth()
  const [current, setCurrent] = useState('')
  const [code, setCode] = useState(null)
  const make = usePost((result) => { setCode(result.code); setCurrent(''); update({ has_recovery_code: true }) })
  const submit = (e) => {
    e.preventDefault()
    make.mutate({ path: '/auth/recovery-code', message: 'Recovery code created.', body: { current_password: current } })
  }
  return (
    <form onSubmit={submit} className="panel max-w-sm">
      <h2>Recovery code</h2>
      <p className="text-muted">Use it on the log-in page if you forget your password. It works once.
        {user.has_recovery_code && !code && ' You already have one; a new code replaces it.'}</p>
      {code && (
        <div className="rounded-lg bg-tint p-3" role="status">
          <b className="block font-head text-2xl break-all select-all">{code}</b>
          <span className="text-sm">Write it down now. It is not shown again.</span>
        </div>
      )}
      <Field label="Current password"><input className="input" type="password" required maxLength={72} autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} /></Field>
      <ErrorText error={make.error} />
      <button className="btn" disabled={make.isPending}>{user.has_recovery_code ? 'Create a new code' : 'Create code'}</button>
    </form>
  )
}

export default function Account() {
  const { signIn } = useAuth()
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const save = usePost((session) => { signIn(session); setCurrent(''); setNext('') })
  const submit = (e) => {
    e.preventDefault()
    save.mutate({ path: '/auth/password', message: 'Password changed.', body: { current_password: current, new_password: next } })
  }
  return (
    <>
      <PageHeader title="Password and recovery" note="Changing your password signs out your other devices." />
      <form onSubmit={submit} className="panel max-w-sm">
        <h2>Your password</h2>
        <Field label="Current password"><input className="input" type="password" required maxLength={72} autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} /></Field>
        <Field label="New password (8 characters or more)"><input className="input" type="password" required minLength={8} maxLength={72} autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} /></Field>
        <ErrorText error={save.error} />
        <button className="btn" disabled={save.isPending}>Change password</button>
      </form>
      <RecoveryCode />
    </>
  )
}
