import { useState } from 'react'
import { useGet } from '../api/hooks'
import RowActions from '../components/RowActions'
import { Fields } from '../components/CreateForm'
import { DataTable, status } from '../components/ui'

const FIELDS = [
  { name: 'name', label: 'Name' }, { name: 'email', label: 'Email', type: 'email', optional: true },
  { name: 'phone', label: 'Phone', optional: true },
]

export default function Suppliers() {
  const q = useGet('/suppliers')
  const [editing, setEditing] = useState(null)
  return (
    <div className="space-y-4">
      {/* Remount when the target changes so the fields show that supplier. */}
      <Fields key={editing?.id ?? 'new'} fields={FIELDS} initial={editing}
        {...(editing ? { path: `/suppliers/${editing.id}`, method: 'PATCH', onDone: () => setEditing(null) } : { path: '/suppliers' })} />
      {editing && <button type="button" className="link text-sm" onClick={() => setEditing(null)}>Stop editing {editing.name}</button>}
      <DataTable query={q} empty="No suppliers yet. Add the first one above." columns={[
        { key: 'name', label: 'Name' }, { key: 'email', label: 'Email' }, { key: 'phone', label: 'Phone' },
        { key: 'is_active', label: 'Status', render: (s) => status(s.is_active ? 'active' : 'inactive') },
        { key: 'a', label: '', render: (s) => <RowActions row={s} path="/suppliers" onEdit={() => setEditing(s)} /> }]} />
    </div>
  )
}
