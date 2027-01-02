import { Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { usePost } from '../api/hooks'
import { confirmAction } from '../features/feedback'

/** Deactivate/activate and delete for any record; `fixed` hides switch off and delete, `onEdit` opens a form here, `editTo` opens an edit page. */
export default function RowActions({ row, path, fixed = false, onEdit, editTo }) {
  const save = usePost()
  const url = `${path}/${row.id}`
  const patch = (body) => save.mutate({ path: url, method: 'PATCH', body, notify: true })
  const toggle = async () => {
    if (!row.is_active || await confirmAction({ title: `Deactivate ${row.name}?`, body: 'It stays in history and can be activated again.', action: 'Deactivate' })) patch({ is_active: !row.is_active })
  }
  const remove = async () => {
    if (await confirmAction({ title: `Delete ${row.name}?`, body: 'This cannot be undone.', action: 'Delete', danger: true })) save.mutate({ path: url, method: 'DELETE', notify: true })
  }
  return (
    <div className="flex flex-wrap items-center justify-end gap-2 2xl:flex-nowrap">
      {onEdit && <button type="button" className="btn-light" onClick={onEdit}>Edit</button>}
      {editTo && <Link className="btn-light" to={editTo}>Edit</Link>}
      {!fixed && <>
      <button type="button" className="btn-light" onClick={toggle} disabled={save.isPending}>{row.is_active ? 'Deactivate' : 'Activate'}</button>
      <button type="button" className="btn-light text-out" aria-label={`Delete ${row.name}`} title="Delete" onClick={remove} disabled={save.isPending}><Trash2 size={16} /></button>
      </>}
    </div>
  )
}
