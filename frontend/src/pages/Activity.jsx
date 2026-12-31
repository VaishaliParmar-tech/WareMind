import { useState } from 'react'
import { useGet } from '../api/hooks'
import { DataTable, Highlights, PageHeader, Pager, when, words } from '../components/ui'

const show = (values) => Object.entries(values ?? {}).map(([k, v]) => `${k.replaceAll('_', ' ')}: ${v}`).join(', ')

export default function Activity() {
  const [page, setPage] = useState(1)
  const q = useGet(`/activity?page=${page}`)
  return (
    <>
      <PageHeader title="Activity log" />
      <Highlights page="activity" />
      <DataTable query={q} columns={[
        { key: 'created_at', label: 'When', render: (r) => when(r.created_at) }, { key: 'user', label: 'Who' },
        { key: 'action', label: 'Action', render: (r) => words(r.action.replace('.', ': ')) },
        { key: 'details', label: 'Details', render: (r) => (r.old_values ? `${show(r.old_values)} → ${show(r.new_values)}` : show(r.new_values) || '—') }]} />
      <Pager data={q.data} page={page} setPage={setPage} />
    </>
  )
}
