# Database schema (generated from the models; matches migrations 0001-0009)

## organizations

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| name | TEXT | no |  |
| is_active | BOOLEAN | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## permissions

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| code | TEXT | no |  |
| description | TEXT | yes |  |

## categories

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK categories.organization_id, FK organizations.id |
| name | TEXT | no |  |
| parent_id | BIGINT | yes | FK categories.id |

## roles

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id |
| name | TEXT | no |  |

## suppliers

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id |
| name | TEXT | no |  |
| email | TEXT | yes |  |
| phone | TEXT | yes |  |
| is_active | BOOLEAN | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## units_of_measure

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id |
| code | TEXT | no |  |
| name | TEXT | no |  |

## users

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id |
| email | TEXT | no |  |
| full_name | TEXT | no |  |
| password_hash | TEXT | no |  |
| recovery_hash | TEXT | yes |  |
| is_active | BOOLEAN | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## warehouses

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id |
| code | TEXT | no |  |
| name | TEXT | no |  |
| address | TEXT | yes |  |
| capacity | NUMERIC(18, 4) | yes |  |
| is_default | BOOLEAN | no |  |
| is_active | BOOLEAN | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## audit_logs

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id, FK users.organization_id |
| user_id | BIGINT | yes | FK users.id |
| action | TEXT | no |  |
| entity_type | TEXT | no |  |
| entity_id | BIGINT | yes |  |
| old_values | JSONB | yes |  |
| new_values | JSONB | yes |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## locations

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id, FK warehouses.organization_id |
| warehouse_id | BIGINT | no | FK warehouses.id |
| code | TEXT | no |  |
| name | TEXT | no |  |
| capacity | NUMERIC(18, 4) | yes |  |
| is_main | BOOLEAN | no |  |
| is_active | BOOLEAN | no |  |

## purchase_orders

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id, FK suppliers.organization_id, FK users.organization_id, FK warehouses.organization_id |
| po_number | TEXT | no |  |
| supplier_id | BIGINT | no | FK suppliers.id |
| warehouse_id | BIGINT | no | FK warehouses.id |
| status | TEXT | no |  |
| ordered_at | TIMESTAMP WITH TIME ZONE | yes |  |
| expected_date | DATE | yes |  |
| created_by | BIGINT | no | FK users.id |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## role_permissions

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| organization_id | BIGINT | no | FK roles.organization_id |
| role_id | BIGINT | no | PK, FK roles.id |
| permission_id | BIGINT | no | PK, FK permissions.id |

## sales_orders

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id, FK users.organization_id |
| order_number | TEXT | no |  |
| customer_name | TEXT | no |  |
| status | TEXT | no |  |
| created_by | BIGINT | no | FK users.id |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## user_roles

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| organization_id | BIGINT | no | FK roles.organization_id, FK users.organization_id |
| user_id | BIGINT | no | PK, FK users.id |
| role_id | BIGINT | no | PK, FK roles.id |

## dispatches

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id, FK sales_orders.organization_id, FK users.organization_id |
| dispatch_number | TEXT | no |  |
| sales_order_id | BIGINT | no | FK sales_orders.id |
| created_by | BIGINT | no | FK users.id |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## goods_receipts

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK locations.organization_id, FK organizations.id, FK purchase_orders.organization_id, FK users.organization_id |
| receipt_number | TEXT | no |  |
| purchase_order_id | BIGINT | no | FK purchase_orders.id |
| location_id | BIGINT | no | FK locations.id |
| created_by | BIGINT | no | FK users.id |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## products

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK categories.organization_id, FK locations.organization_id, FK organizations.id, FK units_of_measure.organization_id |
| sku | TEXT | no |  |
| barcode | TEXT | yes |  |
| name | TEXT | no |  |
| category_id | BIGINT | yes | FK categories.id |
| unit_id | BIGINT | no | FK units_of_measure.id |
| location_id | BIGINT | yes | FK locations.id |
| reorder_point | NUMERIC(18, 4) | no |  |
| reorder_qty | NUMERIC(18, 4) | no |  |
| space_per_unit | NUMERIC(18, 4) | no |  |
| unit_cost | NUMERIC(14, 2) | yes |  |
| is_active | BOOLEAN | no |  |
| low_alerted | BOOLEAN | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## stock_counts

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK locations.organization_id, FK organizations.id, FK users.organization_id, FK users.organization_id |
| count_number | TEXT | no |  |
| location_id | BIGINT | no | FK locations.id |
| status | TEXT | no |  |
| created_by | BIGINT | no | FK users.id |
| approved_by | BIGINT | yes | FK users.id |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## stock_transfers

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK locations.organization_id, FK locations.organization_id, FK organizations.id, FK users.organization_id, FK users.organization_id |
| transfer_number | TEXT | no |  |
| from_location_id | BIGINT | no | FK locations.id |
| to_location_id | BIGINT | no | FK locations.id |
| status | TEXT | no |  |
| requested_by | BIGINT | no | FK users.id |
| approved_by | BIGINT | yes | FK users.id |
| shipped_at | TIMESTAMP WITH TIME ZONE | yes |  |
| received_at | TIMESTAMP WITH TIME ZONE | yes |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## purchase_order_items

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id, FK products.organization_id, FK purchase_orders.organization_id |
| purchase_order_id | BIGINT | no | FK purchase_orders.id |
| product_id | BIGINT | no | FK products.id |
| qty_ordered | NUMERIC(18, 4) | no |  |
| qty_received | NUMERIC(18, 4) | no |  |
| unit_price | NUMERIC(18, 4) | yes |  |

## sales_order_items

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id, FK products.organization_id, FK sales_orders.organization_id |
| sales_order_id | BIGINT | no | FK sales_orders.id |
| product_id | BIGINT | no | FK products.id |
| qty_ordered | NUMERIC(18, 4) | no |  |
| qty_dispatched | NUMERIC(18, 4) | no |  |
| unit_price | NUMERIC(18, 4) | yes |  |

## stock_balances

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| organization_id | BIGINT | no | PK, FK locations.organization_id, FK organizations.id, FK products.organization_id |
| product_id | BIGINT | no | PK, FK products.id |
| location_id | BIGINT | no | PK, FK locations.id |
| on_hand | NUMERIC(18, 4) | no |  |
| reserved | NUMERIC(18, 4) | no |  |
| available | NUMERIC(18, 4) | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |

## stock_count_items

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id, FK products.organization_id, FK stock_counts.organization_id |
| stock_count_id | BIGINT | no | FK stock_counts.id |
| product_id | BIGINT | no | FK products.id |
| system_qty | NUMERIC(18, 4) | no |  |
| counted_qty | NUMERIC(18, 4) | yes |  |
| variance | NUMERIC(18, 4) | yes |  |

## stock_transactions

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK dispatches.organization_id, FK goods_receipts.organization_id, FK organizations.id, FK stock_counts.organization_id, FK stock_transactions.organization_id, FK stock_transfers.organization_id, FK users.organization_id |
| idempotency_key | TEXT | no |  |
| request_hash | TEXT | no |  |
| transaction_type | TEXT | no |  |
| stock_transfer_id | BIGINT | yes | FK stock_transfers.id |
| goods_receipt_id | BIGINT | yes | FK goods_receipts.id |
| dispatch_id | BIGINT | yes | FK dispatches.id |
| stock_count_id | BIGINT | yes | FK stock_counts.id |
| reverses_transaction_id | BIGINT | yes | FK stock_transactions.id |
| reason | TEXT | yes |  |
| created_by | BIGINT | no | FK users.id |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## stock_transfer_items

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK organizations.id, FK products.organization_id, FK stock_transfers.organization_id |
| stock_transfer_id | BIGINT | no | FK stock_transfers.id |
| product_id | BIGINT | no | FK products.id |
| qty_requested | NUMERIC(18, 4) | no |  |
| qty_shipped | NUMERIC(18, 4) | no |  |
| qty_received | NUMERIC(18, 4) | no |  |
| qty_lost | NUMERIC(18, 4) | no |  |

## write_off_requests

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK locations.organization_id, FK organizations.id, FK products.organization_id, FK users.organization_id, FK users.organization_id |
| product_id | BIGINT | no | FK products.id |
| location_id | BIGINT | no | FK locations.id |
| kind | TEXT | no |  |
| quantity | NUMERIC(18, 4) | no |  |
| reason | TEXT | no |  |
| status | TEXT | no |  |
| request_key | TEXT | no |  |
| requested_by | BIGINT | no | FK users.id |
| decided_by | BIGINT | yes | FK users.id |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| decided_at | TIMESTAMP WITH TIME ZONE | yes |  |

## dispatch_items

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK dispatches.organization_id, FK locations.organization_id, FK organizations.id, FK sales_order_items.organization_id |
| dispatch_id | BIGINT | no | FK dispatches.id |
| sales_order_item_id | BIGINT | no | FK sales_order_items.id |
| location_id | BIGINT | no | FK locations.id |
| quantity | NUMERIC(18, 4) | no |  |

## goods_receipt_items

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK goods_receipts.organization_id, FK organizations.id, FK products.organization_id, FK purchase_order_items.organization_id |
| goods_receipt_id | BIGINT | no | FK goods_receipts.id |
| purchase_order_item_id | BIGINT | no | FK purchase_order_items.id |
| product_id | BIGINT | no | FK products.id |
| qty_accepted | NUMERIC(18, 4) | no |  |
| qty_rejected | NUMERIC(18, 4) | no |  |
| reject_reason | TEXT | yes |  |

## stock_movements

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK locations.organization_id, FK organizations.id, FK products.organization_id, FK stock_transactions.organization_id |
| transaction_id | BIGINT | no | FK stock_transactions.id |
| product_id | BIGINT | no | FK products.id |
| location_id | BIGINT | no | FK locations.id |
| movement_type | TEXT | no |  |
| quantity | NUMERIC(18, 4) | no |  |
| balance_after | NUMERIC(18, 4) | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |

## stock_reservations

| Column | Type | Null | Key |
| --- | --- | --- | --- |
| id | BIGINT | no | PK |
| organization_id | BIGINT | no | FK locations.organization_id, FK organizations.id, FK products.organization_id, FK sales_order_items.organization_id |
| sales_order_item_id | BIGINT | no | FK sales_order_items.id |
| product_id | BIGINT | no | FK products.id |
| location_id | BIGINT | no | FK locations.id |
| quantity | NUMERIC(18, 4) | no |  |
| status | TEXT | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
