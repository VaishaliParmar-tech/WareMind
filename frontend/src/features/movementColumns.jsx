import { change, place, when, words } from '../components/ui'

/** The columns every list of stock entries shares. */
export const movementColumns = [
  { key: 'created_at', label: 'When', render: (r) => when(r.created_at) }, { key: 'product', label: 'Product' },
  { key: 'location', label: 'Location', render: (r) => place(r.warehouse, r.location) }, { key: 'movement_type', label: 'Type', render: (r) => words(r.movement_type) },
  { key: 'quantity', label: 'Change', numeric: true, render: (r) => change(r.quantity) },
]
export const byAndReason = [{ key: 'user', label: 'By' }, { key: 'reason', label: 'Reason' }]
