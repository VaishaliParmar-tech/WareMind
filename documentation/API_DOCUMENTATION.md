# API (generated from the code)
All paths need `Authorization: Bearer <token>` except register, login and health. Stock posts need `Idempotency-Key`. Interactive docs: http://localhost:8000/docs

| Method | Path | Body fields (? = optional) |
| --- | --- | --- |
| POST | /api/auth/register | organization_name, full_name, email, password |
| POST | /api/auth/login | email, password |
| GET | /api/auth/me |  |
| POST | /api/auth/recovery-code | current_password |
| POST | /api/auth/reset-password | email, code, new_password |
| GET | /api/users |  |
| POST | /api/users | full_name, email, password, role |
| PATCH | /api/users/{user_id} | is_active?, role?, password? |
| POST | /api/auth/password | current_password, new_password |
| GET | /api/lookups |  |
| POST | /api/warehouses | code?, name, address?, capacity? |
| POST | /api/locations | warehouse_id, code?, name, capacity? |
| GET | /api/products |  |
| POST | /api/products | sku?, location_id?, name, unit_id, category?, barcode?, reorder_point?, unit_cost?, space_per_unit? |
| GET | /api/products/next-sku |  |
| GET | /api/products/{item_id} |  |
| PATCH | /api/products/{item_id} | location_id?, name?, unit_id?, reorder_point?, unit_cost?, category?, barcode?, is_active?, space_per_unit? |
| DELETE | /api/products/{item_id} |  |
| POST | /api/products/import | csv |
| PATCH | /api/warehouses/{item_id} | code?, name?, address?, capacity?, is_active? |
| DELETE | /api/warehouses/{item_id} |  |
| PATCH | /api/locations/{item_id} | code?, name?, capacity?, is_active? |
| DELETE | /api/locations/{item_id} |  |
| GET | /api/stock |  |
| GET | /api/stock/summary |  |
| GET | /api/movements |  |
| POST | /api/stock/actions/{action} | items, location_id, reason? |
| POST | /api/transactions/{transaction_id}/reverse | reason |
| GET | /api/transfers |  |
| POST | /api/transfers | items, from_location_id, to_location_id |
| POST | /api/transfers/{transfer_id}/receive | items? |
| POST | /api/transfers/{transfer_id}/cancel |  |
| GET | /api/locations/summary |  |
| GET | /api/warehouses/summary |  |
| GET | /api/dashboard |  |
| GET | /api/suppliers |  |
| POST | /api/suppliers | name, email?, phone? |
| PATCH | /api/suppliers/{item_id} | name?, email?, phone?, is_active? |
| DELETE | /api/suppliers/{item_id} |  |
| GET | /api/purchases |  |
| POST | /api/purchases | items, supplier_id, warehouse_id, expected_date? |
| PUT | /api/purchases/{order_id} | items, supplier_id, warehouse_id, expected_date? |
| POST | /api/purchases/{order_id}/receive | location_id, items |
| POST | /api/purchases/{order_id}/{action} |  |
| GET | /api/sales |  |
| POST | /api/sales | items, customer_name |
| PUT | /api/sales/{order_id} | items, customer_name |
| POST | /api/sales/{order_id}/dispatch | items? |
| POST | /api/sales/{order_id}/reserve |  |
| POST | /api/sales/{order_id}/cancel |  |
| GET | /api/counts |  |
| POST | /api/counts | location_id |
| GET | /api/counts/{count_id} |  |
| POST | /api/counts/{count_id}/submit | items |
| POST | /api/counts/{count_id}/approve |  |
| POST | /api/counts/{count_id}/cancel |  |
| GET | /api/activity |  |
| GET | /api/highlights/{page} |  |
| GET | /api/writeoffs |  |
| POST | /api/writeoffs | items, location_id, kind, reason |
| POST | /api/writeoffs/{request_id}/approve |  |
| POST | /api/writeoffs/{request_id}/reject |  |
| GET | /api/notifications |  |
| GET | /api/reports/{name} |  |
| GET | /api/health |  |
