import { useRef, useState } from 'react'
import { usePost } from '../api/hooks'
import { ErrorText, Field } from '../components/ui'

const TEMPLATE = 'sku,name,unit,category,barcode,reorder_point,unit_cost,space_per_unit\n'
  + 'BOLT-8,Hex bolt M8,PCS,Hardware,,50,2.50,1\n'
const LIMIT = 300_000

export default function ImportProducts() {
  const file = useRef(null)
  const [problem, setProblem] = useState(null)
  const save = usePost(() => { file.current.value = '' })
  const submit = async (e) => {
    e.preventDefault()
    setProblem(null); save.reset()
    const text = await file.current.files[0].text()
    if (text.length > LIMIT) return setProblem(new Error('This file is too big. Split it into smaller files.'))
    save.mutate({ path: '/products/import', body: { csv: text }, message: 'Products imported.' })
  }
  const template = `data:text/csv;charset=utf-8,${encodeURIComponent(TEMPLATE)}`
  return (
    <form onSubmit={submit} className="space-y-3">
      <p className="text-muted">Start from the <a className="link" href={template} download="products-template.csv">template file</a>.
        Only SKU, name and unit are needed. If any row has a mistake, nothing is imported.</p>
      <Field label="CSV file"><input ref={file} className="input" type="file" accept=".csv,text/csv" required /></Field>
      <ErrorText error={problem ?? save.error} />
      <button className="btn" disabled={save.isPending}>{save.isPending ? 'Importing…' : 'Import products'}</button>
    </form>
  )
}
