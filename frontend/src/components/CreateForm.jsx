import { useState } from 'react'
import { usePost } from '../api/hooks'
import { Disclosure, ErrorText, Field } from './ui'

/** A small "add record" form. fields: [{ name, label, type?, options?: [[value, label]], optional? }] */
export default function CreateForm(props) {
  return <Disclosure title={props.title}><Fields {...props} /></Disclosure>
}

/** The same fields add a record (POST) or edit one (PATCH with `initial` values). */
export function Fields({ path, fields, transform = (v) => v, method = 'POST', initial, onDone, hint }) {
  const empty = Object.fromEntries(fields.map((f) => [f.name, '']))
  const [values, setValues] = useState(initial ? () => Object.fromEntries(fields.map((f) => [f.name, initial[f.name] ?? ''])) : empty)
  const save = usePost((data) => (onDone ? onDone(data) : setValues(empty)))
  const submit = (e) => {
    e.preventDefault()
    // Adding skips blank fields; editing sends them as null so a value can be cleared.
    const body = method === 'POST'
      ? Object.fromEntries(Object.entries(values).filter(([, v]) => v !== ''))
      : Object.fromEntries(Object.entries(values).map(([k, v]) => [k, v === '' ? null : v]))
    save.mutate({ path, method, body: transform(body) })
  }
  return (
    <form onSubmit={submit} className="space-y-4">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {fields.map((f) => {
          const props = { className: 'input', value: values[f.name], required: !f.optional, placeholder: f.placeholder,
            onChange: (e) => { setValues({ ...values, [f.name]: e.target.value }) } }
          return (
            <Field key={f.name} label={f.optional ? `${f.label} (optional)` : f.label}>
              {f.options
                ? <select {...props}><option value="">Select…</option>{f.options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
                : <input {...props} type={f.type ?? 'text'} min={f.type === 'number' ? 0 : undefined}
                    step={f.type === 'number' ? 'any' : undefined} minLength={f.type === 'password' ? 8 : undefined} />}
            </Field>
          )
        })}
      </div>
      {hint?.(values)}
      <ErrorText error={save.error} />
      <div className="flex items-center gap-3">
        <button className="btn" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Save'}</button>
      </div>
    </form>
  )
}
