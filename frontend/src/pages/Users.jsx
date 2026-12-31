import { confirmAction } from '../features/feedback'
import { useGet, usePost } from '../api/hooks'
import CreateForm from '../components/CreateForm'
import { AskText, DataTable, Highlights, PageHeader, status } from '../components/ui'
import { useAuth } from '../features/auth'

const ROLES = ['Admin', 'Manager', 'Staff']

export default function Users() {
  const { user } = useAuth()
  const q = useGet('/users')
  const act = usePost()
  const patch = (row, body) => act.mutate({ path: `/users/${row.id}`, method: 'PATCH', body, notify: true })
  return (
    <>
      <PageHeader title="Users" note="Staff move stock. Managers also approve counts and manage orders. Admins can do everything." />
      <Highlights page="users" />
      <CreateForm title="Add user" path="/users" fields={[
        { name: 'full_name', label: 'Name' }, { name: 'email', label: 'Email', type: 'email' },
        { name: 'password', label: 'Temporary password', type: 'password' },
        { name: 'role', label: 'Role', options: ROLES.map((r) => [r, r]) }]} />
      <DataTable query={q} columns={[
        { key: 'full_name', label: 'Name' }, { key: 'email', label: 'Email' },
        { key: 'role', label: 'Role', render: (r) => (r.id === user.id ? r.role : (
          <select className="input w-36" aria-label={`Role of ${r.full_name}`} value={r.role} disabled={act.isPending}
            onChange={(e) => patch(r, { role: e.target.value })}>{ROLES.map((x) => <option key={x}>{x}</option>)}</select>)) },
        { key: 'is_active', label: 'Status', render: (r) => status(r.is_active ? 'active' : 'inactive') },
        { key: 'a', label: '', render: (r) => (r.id === user.id ? <span className="text-muted">You</span> : (
          <div className="flex flex-wrap justify-end gap-2">
            <AskText button="Reset password" label="New password" submit="Save password" type="password" minLength={8} maxLength={72}
              disabled={act.isPending} onSubmit={(password) => patch(r, { password })} />
            <button className="btn-light" disabled={act.isPending}
              onClick={async () => (!r.is_active || await confirmAction({ title: `Deactivate ${r.full_name}?`, body: 'They will be signed out and cannot log in.', action: 'Deactivate', danger: true })) && patch(r, { is_active: !r.is_active })}>
              {r.is_active ? 'Deactivate' : 'Activate'}</button>
          </div>)) }]} />
    </>
  )
}
