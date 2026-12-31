import { Link } from 'react-router-dom'
import OperationPage from '../features/OperationPage'

export default function Adjustments() {
  return (
    <OperationPage title="Adjustments" note="Write off damaged, expired or lost stock. If the shelf does not match, count it."
      highlights="adjustments" form="New adjustment" recent="Adjustment history"
      actions={['damage', 'expiry', 'loss']} types="damage,expiry,loss,count_adjustment">
      <Link className="btn-light" to="/counts">Count and correct</Link>
    </OperationPage>
  )
}
