import { NavLink, Outlet, Route, Routes } from 'react-router-dom'
import { Highlights, PageHeader } from '../components/ui'
import { useAuth } from '../features/auth'
import { EditLocation, EditWarehouse, NewLocation, NewWarehouse } from '../features/PlaceForms'
import { LocationPreview, WarehousePreview } from '../features/PlacePreview'
import { LocationReport, WarehouseReport } from '../features/PlaceReports'

/** Title, four figures, then the two tabs. */
function Overview() {
  return (
    <>
      <PageHeader title="Warehouses" note="Your warehouses and the locations inside them." />
      <Highlights page="warehouses" />
      <nav className="tabs" aria-label="Warehouses or locations">
        <NavLink to="/warehouses" end>Warehouses</NavLink>
        <NavLink to="/warehouses/locations" end>Locations</NavLink>
      </nav>
      <Outlet />
    </>
  )
}

export default function Warehouses() {
  const manage = useAuth().can('catalog.manage')
  return (
    <Routes>
      <Route element={<Overview />}>
        <Route index element={<WarehouseReport />} />
        <Route path="locations" element={<LocationReport />} />
      </Route>
      <Route path=":id" element={<WarehousePreview />} />
      <Route path="locations/:id" element={<LocationPreview />} />
      {manage && <>
        <Route path="new" element={<NewWarehouse />} />
        <Route path=":id/edit" element={<EditWarehouse />} />
        <Route path="locations/new" element={<NewLocation />} />
        <Route path="locations/:id/edit" element={<EditLocation />} />
      </>}
    </Routes>
  )
}
