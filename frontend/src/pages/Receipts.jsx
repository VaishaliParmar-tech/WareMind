import OperationPage from '../features/OperationPage'

export default function Receipts() {
  return <OperationPage title="Receipts" note="Goods coming in: deliveries from suppliers, customer returns and opening stock."
    highlights="receipts" form="New receipt" recent="Recent receipts"
    actions={['receive', 'customer_return', 'opening']} types="receipt,opening,customer_return" />
}
