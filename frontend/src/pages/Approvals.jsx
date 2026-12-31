import { useGet, usePost } from '../api/hooks'
import { qs } from '../api/client'
import { FilterBar, useFilters } from '../components/Filters'
import { DataTable, Highlights, PageHeader, Pager, qty, status, when, words } from '../components/ui'
import { useAuth } from '../features/auth'
import { confirmAction } from '../features/feedback'

export default function Approvals() {
  const { can, user } = useAuth()
  const filters = useFilters()
  const { page, setPage } = filters
  const q = useGet(`/writeoffs${qs({ ...filters.values, page })}`)
  const act = usePost()
  const decide = async (r, yes) => {
    const sure = await confirmAction({ title: yes ? `Write off ${qty(r.quantity)} ${r.unit} of ${r.product}?` : 'Reject this request?',
      body: yes ? 'The stock is removed now.' : 'Stock will not change.', action: yes ? 'Approve' : 'Reject', danger: true })
    if (sure) act.mutate({ path: `/writeoffs/${r.id}/${yes ? 'approve' : 'reject'}`, notify: true, message: yes ? 'Approved and written off.' : 'Request rejected.' })
  }
  return (
    <>
      <PageHeader title="Approvals" note="Write-offs asked for by staff. Stock changes only after approval." />
      <Highlights page="approvals" picked={filters.values.status} onPick={(s) => filters.set('status', s)} />
      <FilterBar filters={filters} fields={[{ key: 'status', type: 'select', label: 'Status', options: ['pending', 'approved', 'rejected'].map((s) => [s, words(s)]) }]} />
      <DataTable query={q} empty="No write-off requests. Staff send them from Adjustments." columns={[
        { key: 'product', label: 'Product' }, { key: 'quantity', label: 'Quantity', render: (r) => `${qty(r.quantity)} ${r.unit}` },
        { key: 'location', label: 'Location', render: (r) => `${r.warehouse} / ${r.location}` },
        { key: 'kind', label: 'Why', render: (r) => `${words(r.kind)}: ${r.reason}` },
        { key: 'asked_by', label: 'Asked by', render: (r) => `${r.asked_by}, ${when(r.created_at)}` },
        { key: 'status', label: 'Status', render: (r) => <>{status(r.status)}{r.decided_by && <span className="block text-sm text-muted">by {r.decided_by}</span>}</> },
        { key: 'a', label: '', render: (r) => r.status === 'pending' && can('stock.adjust') && (
          r.requested_by === user.id && !can('users.manage')
            ? <span className="text-sm text-muted">Needs another manager</span>
            : <div className="flex justify-end gap-2">
                <button type="button" className="btn-light" disabled={act.isPending} onClick={() => decide(r, true)}>Approve</button>
                <button type="button" className="btn-light" disabled={act.isPending} onClick={() => decide(r, false)}>Reject</button>
              </div>) }]} />
      <Pager data={q.data} page={page} setPage={setPage} />
    </>
  )
}
