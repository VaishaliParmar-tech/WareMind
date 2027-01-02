import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useLookups, usePost } from '../api/hooks'
import { ErrorText, Field } from '../components/ui'
import LineItems, { blankLine, toItems } from '../components/LineItems'
import PlacePicker from '../components/PlacePicker'
import { useAuth } from './auth'
import { activeLocations, defaultLocation, usualLocation } from './options'

// [value, choice label, permission, button text, confirmation]
const GROUPS = [
  ['Stock in', [['receive', 'Receive', 'stock.move', 'Receive stock', 'Stock received.'],
    ['customer_return', 'Customer return', 'stock.move', 'Record return', 'Return recorded.'],
    ['opening', 'Opening stock', 'stock.adjust', 'Set opening stock', 'Opening stock saved.']]],
  ['Stock out', [['dispatch', 'Dispatch', 'stock.move', 'Dispatch stock', 'Stock dispatched.'],
    ['supplier_return', 'Return to supplier', 'stock.move', 'Record return', 'Return recorded.'],
    ['damage', 'Damaged', 'stock.adjust', 'Write off', 'Written off.'],
    ['expiry', 'Expired', 'stock.adjust', 'Write off', 'Written off.'],
    ['loss', 'Lost', 'stock.adjust', 'Write off', 'Written off.']]],
  ['Between locations', [['transfer', 'Transfer', 'stock.move', 'Send transfer', 'Transfer sent. Receive it below when it arrives.']]],
]
const ACTIONS = GROUPS.flatMap(([, list]) => list)
const WRITE_OFFS = ['damage', 'expiry', 'loss']

/** "What happened?" as one row of choices. Hidden when there is only one thing it could be. */
function ActionPicker({ action, choices, onPick }) {
  if (choices.length < 2) return null
  return (
    <fieldset className="flex flex-wrap items-center gap-2">
      <legend className="mb-2 text-sm text-muted">What happened?</legend>
      {choices.map(([value, label]) => (
        <label key={value} className="cursor-pointer">
          <input type="radio" name="action" value={value} checked={action === value} className="peer sr-only" onChange={() => onPick(value)} />
          <span className="block rounded-lg border border-ink/25 px-3 py-2 text-sm peer-checked:border-side peer-checked:bg-side peer-checked:text-white peer-focus-visible:outline-3 peer-focus-visible:outline-signal">{label}</span>
        </label>
      ))}
    </fieldset>
  )
}

/** Where it happens: one place, or a from and a to for a transfer. */
function Places({ locations, from, setFrom, to, setTo, transfer }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <PlacePicker locations={locations} value={from} onChange={setFrom} prefix={transfer ? 'From' : ''} />
      {transfer && <PlacePicker locations={locations} value={to} onChange={setTo} prefix="To" />}
    </div>
  )
}

export default function StockForm({ title, actions, close }) {
  const { can } = useAuth()
  const { data: lookups, error } = useLookups()
  // Links from other screens can preselect: /transfers?action=transfer&from=3
  const [params] = useSearchParams()
  // Staff may choose a write-off too; theirs goes to a manager for approval.
  const allowed = (value, permission) => can(permission) || (WRITE_OFFS.includes(value) && can('stock.move'))
  const choices = ACTIONS.filter(([value, , p]) => actions.includes(value) && allowed(value, p))
  const [action, setAction] = useState(() => (choices.some(([a]) => a === params.get('action')) ? params.get('action') : choices[0][0]))
  const [chosen, setFrom] = useState(params.get('from'))
  const [lines, setLines] = useState([blankLine()])
  // Until a place is chosen, use where the first product is usually kept.
  const from = chosen ?? usualLocation(lookups, lines[0]?.product_id) ?? defaultLocation(lookups)
  const [to, setTo] = useState('')
  const [reason, setReason] = useState('')
  const [, , permission, submitLabel, confirmation] = ACTIONS.find(([a]) => a === action)
  const save = usePost(() => { setLines([blankLine()]); setReason(''); close?.() })
  const needsReason = permission === 'stock.adjust'
  const needsApproval = WRITE_OFFS.includes(action) && !can('stock.adjust')
  const transfer = action === 'transfer'

  const submit = (e) => {
    e.preventDefault()
    const items = toItems(lines)
    if (needsApproval) {
      return save.mutate({ path: '/writeoffs', message: 'Sent to a manager for approval.', body: { location_id: Number(from), kind: action, items, reason } })
    }
    save.mutate(transfer
      ? { path: '/transfers', message: confirmation, body: { from_location_id: Number(from), to_location_id: Number(to), items } }
      : { path: `/stock/actions/${action}`, message: confirmation, body: { location_id: Number(from), items, reason: reason || null } })
  }

  return (
    <form onSubmit={submit} className="panel max-w-2xl">
      <h2>{title}</h2>
      <ActionPicker action={action} choices={choices} onPick={(value) => { setAction(value); save.reset() }} />
      <Places locations={activeLocations(lookups)} from={from} setFrom={setFrom} to={to} setTo={setTo} transfer={transfer} />
      <LineItems lines={lines} setLines={setLines} products={lookups?.products} />
      {needsReason && (
        <Field label="Reason"><input className="input" required value={reason} onChange={(e) => setReason(e.target.value)} /></Field>
      )}
      <ErrorText error={save.error || error} />
      <div className="flex flex-wrap gap-2">
        <button className="btn" disabled={save.isPending}>{save.isPending ? 'Saving…' : needsApproval ? 'Send for approval' : submitLabel}</button>
        {close && <button type="button" className="btn-light" onClick={close}>Close</button>}
      </div>
    </form>
  )
}
