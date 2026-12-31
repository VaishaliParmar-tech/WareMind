import OperationPage from '../features/OperationPage'

export default function Deliveries() {
  return <OperationPage title="Deliveries" note="Goods going out: to customers, or back to a supplier."
    highlights="deliveries" form="New delivery" recent="Recent deliveries"
    actions={['dispatch', 'supplier_return']} types="dispatch,supplier_return" />
}
