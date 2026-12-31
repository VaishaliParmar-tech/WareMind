# Stock rules (as implemented)
- available = on_hand - reserved. In transit = transfers with status in_transit.
- services/stock.py: claim idempotency key, lock balances in fixed order, check, update, write ledger and audit,
  commit once. Same key and same data returns the first result; same key with other data is refused.
- Reserved stock cannot be taken by dispatch, transfer, write-off, reversal or count.
- Purchase receiving cannot exceed the outstanding quantity and must be in the order's warehouse.
- Warehouse/location cannot be deactivated while it holds stock, has goods in transit or has an open count;
  a warehouse also not while it has open purchase orders.
- Product cannot be deactivated while it has stock or is on an open order or in-transit transfer.
- Inactive records cannot receive postings, including reversals.

## Reconciliation (must return no rows)
```sql
SELECT b.organization_id, b.product_id, b.location_id
FROM stock_balances b LEFT JOIN stock_movements m USING (organization_id, product_id, location_id)
GROUP BY b.organization_id, b.product_id, b.location_id, b.on_hand
HAVING b.on_hand <> COALESCE(SUM(m.quantity), 0);
```
