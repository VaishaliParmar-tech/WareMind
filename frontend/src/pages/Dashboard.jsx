import { Link } from 'react-router-dom'
import { AlertTriangle, ArrowRightLeft, Package, Warehouse } from 'lucide-react'
import { qs } from '../api/client'
import { useGet, useLookups } from '../api/hooks'
import { FilterBar, useFilters } from '../components/Filters'
import { Dock, Loading } from '../components/scenes'
import { movementColumns } from '../features/movementColumns'
import { CountUp, DataTable, ErrorText, PageHeader, qty } from '../components/ui'
import { useAuth } from '../features/auth'
import { placeFields } from '../features/placeFilters'
import SpaceOverview from '../features/SpaceOverview'

function Figures({ data, narrowed }) {
  const items = [
    [Package, data.products, narrowed ? 'Products stored here' : 'Products', narrowed ? '/stock' : '/products'],
    [Warehouse, data.locations, narrowed ? 'Locations here' : `Locations in ${data.warehouses} warehouse${data.warehouses === 1 ? '' : 's'}`, '/warehouses'],
    [ArrowRightLeft, data.in_transit, 'Transfers on the way', '/transfers'],
    [AlertTriangle, data.low_stock_count, narrowed ? 'Running low (all warehouses)' : 'Products running low', '/stock', data.low_stock_count > 0],
  ]
  return (
    <div className="mb-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
      {items.map(([Icon, value, label, to, urgent], i) => (
        <Link key={i} to={to} style={{ animationDelay: `${i * 90}ms` }}
          className={`rise group flex items-center gap-3 rounded-xl border p-4 shadow-card transition hover:-translate-y-1 hover:shadow-lg ${urgent ? 'border-signal bg-signal text-on-signal' : 'border-deep bg-deep text-white hover:border-signal'}`}>
          <span className={`grid size-11 shrink-0 place-items-center rounded-lg transition group-hover:scale-110 ${urgent ? 'bg-on-signal text-signal' : 'bg-white/10 text-signal'}`}><Icon size={24} aria-hidden="true" /></span>
          <span><b className={`block font-head text-3xl leading-none ${urgent ? '' : 'text-signal'}`}><CountUp value={value} /></b><span className={`text-sm ${urgent ? 'font-medium' : 'text-white/85'}`}>{label}</span></span>
        </Link>
      ))}
    </div>
  )
}

/** Entries coming in and going out on each of the last seven days. */
function WeekChart({ week }) {
  const top = Math.max(1, ...week.flatMap((d) => [d.in, d.out]))
  const day = (d) => new Date(`${d}T12:00`).toLocaleDateString('en-IN', { weekday: 'short' })
  const bar = (n, colour, i) => (
    <div className="flex h-full w-full max-w-7 flex-col justify-end">
      <span className="text-center text-xs font-semibold tabular-nums">{n || ''}</span>
      <div className={`grow-bar rounded-t ${colour}`} style={{ height: `${(n / top) * 80}%`, minHeight: 2, animationDelay: `${i * 70}ms` }} />
    </div>
  )
  return (
    <section className="rise box mb-6 p-4" style={{ animationDelay: '300ms' }}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2>Stock in and out, last 7 days</h2>
        <p className="flex gap-4 text-sm">
          <span className="flex items-center gap-1.5"><i className="size-3 rounded-sm bg-heading" />Entries in</span>
          <span className="flex items-center gap-1.5"><i className="size-3 rounded-sm bg-signal" />Entries out</span>
        </p>
      </div>
      <div className="mt-3 grid grid-cols-7 gap-2" role="img" aria-label={week.map((d) => `${day(d.date)}: ${d.in} in, ${d.out} out`).join('; ')}>
        {week.map((d, i) => (
          <div key={d.date}>
            <div className="flex h-36 items-end justify-center gap-1 border-b border-rule">{bar(d.in, 'bg-heading', i)}{bar(d.out, 'bg-signal', i)}</div>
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
  return <div className="h-2 w-full bg-rule" aria-hidden="true"><div className="grow-bar-x h-2 bg-out" style={{ width: `${share}%` }} /></div>
}

export default function Dashboard() {
  const { can } = useAuth()
  const { data: notices } = useGet('/notifications', { staleTime: 30_000 })
  const filters = useFilters()
  const { warehouse_id, location_id } = filters.values
  const place = qs({ warehouse_id, location_id }).replace('?', '&')
  const { data, error, isPending } = useGet(`/dashboard?tz_offset=${-new Date().getTimezoneOffset()}${place}`)
  const lookups = useLookups().data
  if (isPending) return <Loading />
  if (!data) return <ErrorText error={error} />
  const narrowed = Boolean(place)
  const fresh = !narrowed && data.recent.length === 0 // nothing recorded anywhere yet
  return (
    <>
      <PageHeader title="Dashboard" note="What is happening in your warehouses.">
        {can('stock.move') && data.recent.length > 0 && <Link className="btn" to="/receipts">Receive stock</Link>}
      </PageHeader>
      <Dock notices={notices} />
      {!fresh && <FilterBar filters={filters} fields={placeFields(lookups?.warehouses ?? [], lookups?.locations ?? [], warehouse_id)} />}
      <Figures data={data} narrowed={narrowed} />
      {!fresh && <SpaceOverview space={data.space} byLocation={narrowed} />}
      {!fresh && <WeekChart week={data.week} />}
      {fresh ? <FirstSteps data={data} /> : (
        <div className="grid gap-8 xl:grid-cols-[1fr_20rem]">
          <section className="order-2 min-w-0 xl:order-1">
            <h2 className="mb-2">Latest movements</h2>
            <DataTable rows={data.recent} empty="No movement here yet." columns={movementColumns} />
            <p className="mt-2"><Link className="link text-sm" to="/movements">See all history</Link></p>
          </section>
          <section className="order-1 xl:order-2">
            <h2 className="mb-2">Needs attention</h2>
            <div className="box px-3">
              {data.in_transit > 0 && (
                <p className="border-b border-rule py-3">
                  <Link className="link" to="/transfers">{many(data.in_transit, 'transfer')} waiting to be received</Link>
                </p>
              )}
              {data.low_stock.map((p) => (
                <div key={p.sku} className="border-b border-rule py-3">
                  <p className="font-medium">{p.name}</p>
                  <p className="mb-1 text-sm text-muted">{qty(p.available)} available, reorder at {qty(p.reorder_point)}</p>
                  <Level available={Number(p.available)} reorder={Number(p.reorder_point)} />
                </div>
              ))}
              {data.low_stock_count > data.low_stock.length && <p className="py-2 text-sm text-muted">{data.low_stock_count - data.low_stock.length} more products are low.</p>}
              {!data.in_transit && !data.low_stock_count && <p className="py-4 text-muted">Nothing is low or waiting.</p>}
            </div>
          </section>
        </div>
      )}
    </>
  )
}
