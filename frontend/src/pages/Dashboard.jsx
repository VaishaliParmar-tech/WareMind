import { Link } from 'react-router-dom'
import { qs } from '../api/client'
import { useGet, useLookups } from '../api/hooks'
import { FilterBar, useFilters } from '../components/Filters'
import { movementColumns } from '../features/movementColumns'
import { DataTable, ErrorText, Figure, PageHeader, qty } from '../components/ui'
import { useAuth } from '../features/auth'
import { placeFields } from '../features/placeFilters'
import SpaceOverview from '../features/SpaceOverview'

function Figures({ data, narrowed }) {
  const items = [
    [data.products, narrowed ? 'Products stored here' : 'Products', narrowed ? '/stock' : '/products'],
    [data.locations, narrowed ? 'Locations here' : `Locations in ${data.warehouses} warehouse${data.warehouses === 1 ? '' : 's'}`, '/warehouses'],
    [data.in_transit, 'Transfers on the way', '/transfers'],
    [data.low_stock_count, narrowed ? 'Running low (all warehouses)' : 'Products running low', '/stock'],
  ]
  return (
    <div className="strip">
      {items.map(([value, label, to]) => <Link key={label} to={to} className="figure"><b><Figure value={value} /></b><span>{label}</span></Link>)}
    </div>
  )
}

/** Entries coming in and going out on each of the last seven days. */
function WeekChart({ week }) {
  const top = Math.max(1, ...week.flatMap((d) => [d.in, d.out]))
  const day = (d) => new Date(`${d}T12:00`).toLocaleDateString('en-IN', { weekday: 'short' })
  const bar = (n, colour) => (
    <div className="flex h-full w-full max-w-7 flex-col justify-end">
      <span className="text-center text-xs font-semibold tabular-nums">{n || ''}</span>
      <div className={`rounded-t-sm ${colour}`} style={{ height: `${(n / top) * 80}%`, minHeight: 2 }} />
    </div>
  )
  return (
    <section className="box mt-6 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2>Stock in and out, last 7 days</h2>
        <p className="flex gap-4 text-sm">
          <span className="flex items-center gap-1.5"><i className="size-3 rounded-sm bg-heading" />Entries in</span>
          <span className="flex items-center gap-1.5"><i className="size-3 rounded-sm bg-signal" />Entries out</span>
        </p>
      </div>
      <div className="mt-3 grid grid-cols-7 gap-2" role="img" aria-label={week.map((d) => `${day(d.date)}: ${d.in} in, ${d.out} out`).join('; ')}>
        {week.map((d) => (
          <div key={d.date}>
            <div className="flex h-36 items-end justify-center gap-1 border-b border-rule">{bar(d.in, 'bg-heading')}{bar(d.out, 'bg-signal')}</div>
            <p className="pt-1 text-center text-sm text-muted">{day(d.date)}</p>
          </div>
        ))}
      </div>
    </section>
  )
}

const many = (n, one) => `${n} ${one}${n === 1 ? '' : 's'}`

/** Shown until the company has recorded its first stock. */
function FirstSteps({ data }) {
  const steps = [
    [data.products > 0, 'Add a product', '/products'],
    [false, 'Receive your first stock (it goes to the Default warehouse unless you choose another)', '/receipts'],
    [data.warehouses > 1, 'Optional: add your own warehouse and its capacity', '/warehouses'],
  ]
  return (
    <section className="panel max-w-xl">
      <h2>Set up your stock register</h2>
      <ol className="list-inside list-decimal">
        {steps.map(([done, label, to]) => (
          <li key={label} className="border-b border-rule py-2 last:border-0">
            {done ? <span className="text-muted line-through">{label}</span> : <Link className="link" to={to}>{label}</Link>}
          </li>
        ))}
      </ol>
    </section>
  )
}

/** How much of the reorder level is still on the shelf. */
function Level({ available, reorder }) {
  const share = reorder > 0 ? Math.min(100, Math.max(0, (available / reorder) * 100)) : 0
  return <div className="h-2 w-full bg-rule" aria-hidden="true"><div className="h-2 bg-out" style={{ width: `${share}%` }} /></div>
}

/** What someone has to act on: transfers to receive and products running low. */
function Attention({ data }) {
  return (
    <section className="box min-w-0 p-4">
      <h2 className="mb-1">Needs attention</h2>
      {data.in_transit > 0 && (
        <p className="border-b border-rule py-3 last:border-0">
          <Link className="link" to="/transfers">{many(data.in_transit, 'transfer')} waiting to be received</Link>
        </p>
      )}
      {data.low_stock.map((p) => (
        <div key={p.sku} className="border-b border-rule py-3 last:border-0">
          <p className="font-medium">{p.name}</p>
          <p className="mb-1 text-sm text-muted">{qty(p.available)} available, reorder at {qty(p.reorder_point)}</p>
          <Level available={Number(p.available)} reorder={Number(p.reorder_point)} />
        </div>
      ))}
      {data.low_stock_count > data.low_stock.length && <p className="py-2 text-sm text-muted">{data.low_stock_count - data.low_stock.length} more products are low.</p>}
      {!data.in_transit && !data.low_stock_count && <p className="py-3 text-muted">Nothing is low or waiting.</p>}
    </section>
  )
}

export default function Dashboard() {
  const { can } = useAuth()
  const filters = useFilters()
  const { warehouse_id, location_id } = filters.values
  const place = qs({ warehouse_id, location_id }).replace('?', '&')
  const { data, error, isPending } = useGet(`/dashboard?tz_offset=${-new Date().getTimezoneOffset()}${place}`)
  const lookups = useLookups().data
  if (isPending) return <p className="text-muted" role="status">Loading…</p>
  if (!data) return <ErrorText error={error} />
  const narrowed = Boolean(place)
  const fresh = !narrowed && data.recent.length === 0 // nothing recorded anywhere yet
  return (
    <>
      <PageHeader title="Dashboard" note="What is happening in your warehouses.">
        {can('stock.move') && data.recent.length > 0 && <Link className="btn" to="/receipts">Receive stock</Link>}
      </PageHeader>
      {!fresh && <FilterBar filters={filters} fields={placeFields(lookups?.warehouses ?? [], lookups?.locations ?? [], warehouse_id)} />}
      <Figures data={data} narrowed={narrowed} />
      {fresh ? <FirstSteps data={data} /> : (
        <>
          <div className={`grid items-start gap-6 ${data.space.length ? 'lg:grid-cols-2' : ''}`}>
            <Attention data={data} />
            <SpaceOverview space={data.space} byLocation={narrowed} />
          </div>
          <section className="mt-6 min-w-0">
            <h2 className="mb-2">Latest movements</h2>
            <DataTable rows={data.recent} empty="No movement here yet." columns={movementColumns} />
            <p className="mt-2"><Link className="link text-sm" to="/movements">See all history</Link></p>
          </section>
          <WeekChart week={data.week} />
        </>
      )}
    </>
  )
}
