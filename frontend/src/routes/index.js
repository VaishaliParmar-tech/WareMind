import { lazy } from 'react'
import { ArrowRightLeft, Boxes, ClipboardCheck, FileDown, History, LayoutDashboard, Package, PackageMinus, PackagePlus, ScrollText, ShieldCheck, ShoppingCart, SlidersHorizontal, Truck,
  Users, Warehouse } from 'lucide-react'

// One list drives both the menu and the router. Pages load only when opened.
const page = (group, path, label, permission, icon, load, nested) => ({ group, path, label, permission, icon, nested, Page: lazy(load) })

export const pages = [
  page('', '/', 'Dashboard', 'stock.view', LayoutDashboard, () => import('../pages/Dashboard')),
  page('Operations', '/receipts', 'Receipts', 'stock.move', PackagePlus, () => import('../pages/Receipts')),
  page('Operations', '/deliveries', 'Deliveries', 'stock.move', PackageMinus, () => import('../pages/Deliveries')),
  page('Operations', '/transfers', 'Transfers', 'stock.view', ArrowRightLeft, () => import('../pages/Transfers')),
  page('Operations', '/adjustments', 'Adjustments', 'stock.move', SlidersHorizontal, () => import('../pages/Adjustments')),
  page('Stock', '/stock', 'Stock', 'stock.view', Boxes, () => import('../pages/Stock')),
  page('Stock', '/counts', 'Counts', 'stock.move', ClipboardCheck, () => import('../pages/Counts')),
  page('Stock', '/approvals', 'Approvals', 'stock.move', ShieldCheck, () => import('../pages/Approvals')),
  page('Stock', '/movements', 'History', 'stock.view', History, () => import('../pages/Movements')),
  page('Orders', '/purchases', 'Purchases', 'stock.view', ShoppingCart, () => import('../pages/Purchases')),
  page('Orders', '/sales', 'Sales', 'stock.view', Truck, () => import('../pages/Sales')),
  page('Orders', '/reports', 'Reports', 'stock.view', FileDown, () => import('../pages/Reports')),
  page('Setup', '/products', 'Products', 'stock.view', Package, () => import('../pages/Products'), true),
  page('Setup', '/warehouses', 'Warehouses', 'stock.view', Warehouse, () => import('../pages/Warehouses'), true),
  page('Setup', '/users', 'Users', 'users.manage', Users, () => import('../pages/Users')),
  page('Setup', '/activity', 'Activity log', 'count.approve', ScrollText, () => import('../pages/Activity')),
]
