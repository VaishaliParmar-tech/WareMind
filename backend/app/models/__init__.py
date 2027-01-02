"""Tables of the approved design that exist so far. Add new ones with a new Alembic migration."""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger, CheckConstraint, Column, Computed, Date, DateTime, ForeignKey, ForeignKeyConstraint, Identity,
    Index, Numeric, Table, Text, UniqueConstraint, func, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

QTY = Numeric(18, 4)


class Base(DeclarativeBase):
    type_annotation_map = {int: BigInteger, str: Text, datetime: DateTime(timezone=True), Decimal: QTY}


def pk() -> Mapped[int]:
    return mapped_column(BigInteger, Identity(always=True), primary_key=True)


def org_fk() -> Mapped[int]:
    return mapped_column(ForeignKey("organizations.id"))


def created() -> Mapped[datetime]:
    return mapped_column(server_default=func.now())


def tenant(*extra):
    """Every business table: (organization_id, id) is unique so other tables can reference it safely."""
    return (*extra, UniqueConstraint("organization_id", "id"))


def ref(column: str, table: str, name: str | None = None):
    """Composite foreign key: a row can never point at another organization's data."""
    return ForeignKeyConstraint(["organization_id", column], [f"{table}.organization_id", f"{table}.id"],
                                name=name)


def active() -> Mapped[bool]:
    return mapped_column(server_default=text("true"))


class Organization(Base):
    __tablename__ = "organizations"
    id: Mapped[int] = pk()
    name: Mapped[str]
    is_active: Mapped[bool] = active()
    created_at: Mapped[datetime] = created()


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    email: Mapped[str]
    full_name: Mapped[str]
    password_hash: Mapped[str]
    recovery_hash: Mapped[str | None]  # one-time code for a forgotten password
    is_active: Mapped[bool] = active()
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(Index("uq_users_email", text("lower(email)"), unique=True))


class Role(Base):
    __tablename__ = "roles"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    name: Mapped[str]
    __table_args__ = tenant(UniqueConstraint("organization_id", "name"))


class Permission(Base):
    __tablename__ = "permissions"
    id: Mapped[int] = pk()
    code: Mapped[str] = mapped_column(unique=True)
    description: Mapped[str | None]


role_permissions = Table(
    "role_permissions", Base.metadata,
    Column("organization_id", BigInteger, nullable=False),
    Column("role_id", BigInteger, primary_key=True),
    Column("permission_id", BigInteger, ForeignKey("permissions.id"), primary_key=True),
    ref("role_id", "roles"),
)

user_roles = Table(
    "user_roles", Base.metadata,
    Column("organization_id", BigInteger, nullable=False),
    Column("user_id", BigInteger, primary_key=True),
    Column("role_id", BigInteger, primary_key=True),
    ref("user_id", "users"),
    ref("role_id", "roles"),
)


class Warehouse(Base):
    __tablename__ = "warehouses"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    code: Mapped[str]
    name: Mapped[str]
    address: Mapped[str | None]
    capacity: Mapped[Decimal | None]  # none means no limit
    is_default: Mapped[bool] = mapped_column(server_default=text("false"))  # built in and locked
    is_active: Mapped[bool] = active()
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(UniqueConstraint("organization_id", "code"), CheckConstraint("capacity > 0"),
                            Index("uq_one_default_warehouse", "organization_id", unique=True, postgresql_where=text("is_default")))


class Location(Base):
    __tablename__ = "locations"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    warehouse_id: Mapped[int]
    code: Mapped[str]
    name: Mapped[str]
    capacity: Mapped[Decimal | None]
    is_main: Mapped[bool] = mapped_column(server_default=text("false"))
    is_active: Mapped[bool] = active()
    __table_args__ = tenant(ref("warehouse_id", "warehouses"), UniqueConstraint("organization_id", "warehouse_id", "code"),
                            CheckConstraint("capacity >= 0"))


class Unit(Base):
    __tablename__ = "units_of_measure"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    code: Mapped[str]
    name: Mapped[str]
    __table_args__ = tenant(UniqueConstraint("organization_id", "code"))


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    name: Mapped[str]
    parent_id: Mapped[int | None]
    __table_args__ = tenant(ref("parent_id", "categories"), UniqueConstraint("organization_id", "name"))


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    sku: Mapped[str]
    barcode: Mapped[str | None]
    name: Mapped[str]
    category_id: Mapped[int | None]
    unit_id: Mapped[int]
    location_id: Mapped[int | None]  # usual place; empty means the default location
    reorder_point: Mapped[Decimal] = mapped_column(server_default=text("0"))
    reorder_qty: Mapped[Decimal] = mapped_column(server_default=text("0"))
    space_per_unit: Mapped[Decimal] = mapped_column(server_default=text("1"))
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    is_active: Mapped[bool] = active()
    low_alerted: Mapped[bool] = mapped_column(server_default=text("false"))  # a low-stock email has gone out
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(
        UniqueConstraint("organization_id", "sku"), UniqueConstraint("organization_id", "barcode"),
        ref("category_id", "categories"), ref("unit_id", "units_of_measure"), ref("location_id", "locations"),
        CheckConstraint("reorder_point >= 0"), CheckConstraint("reorder_qty >= 0"), CheckConstraint("space_per_unit > 0"), CheckConstraint("unit_cost >= 0"),
    )


class Transfer(Base):
    __tablename__ = "stock_transfers"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    transfer_number: Mapped[str]
    from_location_id: Mapped[int]
    to_location_id: Mapped[int]
    status: Mapped[str] = mapped_column(server_default=text("'draft'"))
    requested_by: Mapped[int]
    approved_by: Mapped[int | None]
    shipped_at: Mapped[datetime | None]
    received_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(
        UniqueConstraint("organization_id", "transfer_number"),
        ref("from_location_id", "locations"), ref("to_location_id", "locations"),
        ref("requested_by", "users"), ref("approved_by", "users"),
        CheckConstraint("from_location_id <> to_location_id"),
        CheckConstraint("status IN ('draft','approved','in_transit','received','cancelled')"),
        Index("ix_transfers_status", "organization_id", "status"),
    )


class TransferItem(Base):
    __tablename__ = "stock_transfer_items"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    stock_transfer_id: Mapped[int]
    product_id: Mapped[int]
    qty_requested: Mapped[Decimal]
    qty_shipped: Mapped[Decimal] = mapped_column(server_default=text("0"))
    qty_received: Mapped[Decimal] = mapped_column(server_default=text("0"))
    qty_lost: Mapped[Decimal] = mapped_column(server_default=text("0"))
    __table_args__ = tenant(
        ref("stock_transfer_id", "stock_transfers"), ref("product_id", "products"),
        UniqueConstraint("organization_id", "stock_transfer_id", "product_id"),
        CheckConstraint("qty_requested > 0"), CheckConstraint("qty_shipped >= 0"),
        CheckConstraint("qty_received >= 0"), CheckConstraint("qty_lost >= 0"),
        CheckConstraint("qty_received + qty_lost <= qty_shipped"),
    )


class StockTransaction(Base):
    __tablename__ = "stock_transactions"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    idempotency_key: Mapped[str]
    request_hash: Mapped[str]
    transaction_type: Mapped[str]
    stock_transfer_id: Mapped[int | None]
    goods_receipt_id: Mapped[int | None]
    dispatch_id: Mapped[int | None]
    stock_count_id: Mapped[int | None]
    reverses_transaction_id: Mapped[int | None]
    reason: Mapped[str | None]
    created_by: Mapped[int]
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(
        UniqueConstraint("organization_id", "idempotency_key"),
        UniqueConstraint("organization_id", "reverses_transaction_id"),
        UniqueConstraint("organization_id", "goods_receipt_id", "transaction_type", name="uq_stock_tx_goods_receipt"),
        UniqueConstraint("organization_id", "dispatch_id", "transaction_type", name="uq_stock_tx_dispatch"),
        UniqueConstraint("organization_id", "stock_count_id", "transaction_type", name="uq_stock_tx_stock_count"),
        ref("goods_receipt_id", "goods_receipts", "fk_stock_tx_goods_receipt"), ref("dispatch_id", "dispatches", "fk_stock_tx_dispatch"),
        ref("stock_count_id", "stock_counts", "fk_stock_tx_stock_count"),
        ref("stock_transfer_id", "stock_transfers"), ref("reverses_transaction_id", "stock_transactions"),
        ref("created_by", "users"),
        CheckConstraint("transaction_type IN ('opening','receipt','dispatch','transfer_ship','transfer_receive',"
                        "'return','write_off','count_adjustment','reversal')"),
    )


class StockMovement(Base):
    __tablename__ = "stock_movements"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    transaction_id: Mapped[int]
    product_id: Mapped[int]
    location_id: Mapped[int]
    movement_type: Mapped[str]
    quantity: Mapped[Decimal]
    balance_after: Mapped[Decimal]
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(
        ref("transaction_id", "stock_transactions"), ref("product_id", "products"), ref("location_id", "locations"),
        CheckConstraint("quantity <> 0"), CheckConstraint("balance_after >= 0"),
        CheckConstraint(
            "(movement_type IN ('opening','receipt','transfer_in','customer_return') AND quantity > 0) OR "
            "(movement_type IN ('dispatch','transfer_out','supplier_return','damage','expiry','loss') AND quantity < 0) OR "
            "movement_type IN ('count_adjustment','reversal')"),
        Index("ix_movements_recent", "organization_id", "id"),
        Index("ix_movements_product", "organization_id", "product_id", "location_id", "created_at"),
        Index("ix_movements_tx", "organization_id", "transaction_id"),
    )


class StockBalance(Base):
    __tablename__ = "stock_balances"
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(primary_key=True)
    location_id: Mapped[int] = mapped_column(primary_key=True)
    on_hand: Mapped[Decimal] = mapped_column(server_default=text("0"))
    reserved: Mapped[Decimal] = mapped_column(server_default=text("0"))
    available: Mapped[Decimal] = mapped_column(QTY, Computed("on_hand - reserved", persisted=True))
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    __table_args__ = (
        ref("product_id", "products"), ref("location_id", "locations"),
        CheckConstraint("on_hand >= 0"), CheckConstraint("reserved >= 0"), CheckConstraint("reserved <= on_hand"),
        Index("ix_balances_location", "organization_id", "location_id"),
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    user_id: Mapped[int | None]
    action: Mapped[str]
    entity_type: Mapped[str]
    entity_id: Mapped[int | None]
    old_values: Mapped[dict | None] = mapped_column(JSONB)
    new_values: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(ref("user_id", "users"),
                            Index("ix_audit_entity", "organization_id", "entity_type", "entity_id", "created_at"))


class Supplier(Base):
    __tablename__ = "suppliers"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    name: Mapped[str]
    email: Mapped[str | None]
    phone: Mapped[str | None]
    is_active: Mapped[bool] = active()
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(UniqueConstraint("organization_id", "name"))


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    po_number: Mapped[str]
    supplier_id: Mapped[int]
    warehouse_id: Mapped[int]
    status: Mapped[str] = mapped_column(server_default=text("'draft'"))
    ordered_at: Mapped[datetime | None]
    expected_date: Mapped[date | None] = mapped_column(Date)
    created_by: Mapped[int]
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(
        UniqueConstraint("organization_id", "po_number"), ref("supplier_id", "suppliers"),
        ref("warehouse_id", "warehouses"), ref("created_by", "users"),
        CheckConstraint("status IN ('draft','approved','partially_received','received','cancelled')"),
        Index("ix_po_open", "organization_id", "status", "expected_date"))


class PurchaseOrderItem(Base):
    __tablename__ = "purchase_order_items"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    purchase_order_id: Mapped[int]
    product_id: Mapped[int]
    qty_ordered: Mapped[Decimal]
    qty_received: Mapped[Decimal] = mapped_column(server_default=text("0"))
    unit_price: Mapped[Decimal | None]
    __table_args__ = tenant(
        CheckConstraint("unit_price >= 0", name="ck_purchase_order_items_unit_price"),
        ref("purchase_order_id", "purchase_orders"), ref("product_id", "products"),
        UniqueConstraint("organization_id", "purchase_order_id", "product_id"),
        CheckConstraint("qty_ordered > 0"), CheckConstraint("qty_received >= 0"),
        CheckConstraint("qty_received <= qty_ordered"))


class GoodsReceipt(Base):
    __tablename__ = "goods_receipts"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    receipt_number: Mapped[str]
    purchase_order_id: Mapped[int]
    location_id: Mapped[int]
    created_by: Mapped[int]
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(
        UniqueConstraint("organization_id", "receipt_number"), ref("purchase_order_id", "purchase_orders"),
        ref("location_id", "locations"), ref("created_by", "users"))


class GoodsReceiptItem(Base):
    __tablename__ = "goods_receipt_items"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    goods_receipt_id: Mapped[int]
    purchase_order_item_id: Mapped[int]
    product_id: Mapped[int]
    qty_accepted: Mapped[Decimal]
    qty_rejected: Mapped[Decimal] = mapped_column(server_default=text("0"))
    reject_reason: Mapped[str | None]
    __table_args__ = tenant(
        ref("goods_receipt_id", "goods_receipts"), ref("purchase_order_item_id", "purchase_order_items"),
        ref("product_id", "products"), CheckConstraint("qty_accepted >= 0 AND qty_rejected >= 0 AND qty_accepted + qty_rejected > 0",
                                                    name="goods_receipt_items_quantities_check"))


class SalesOrder(Base):
    __tablename__ = "sales_orders"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    order_number: Mapped[str]
    customer_name: Mapped[str]
    status: Mapped[str] = mapped_column(server_default=text("'draft'"))
    created_by: Mapped[int]
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(
        UniqueConstraint("organization_id", "order_number"), ref("created_by", "users"),
        CheckConstraint("status IN ('draft','confirmed','partially_dispatched','dispatched','cancelled')"),
        Index("ix_so_status", "organization_id", "status"))


class SalesOrderItem(Base):
    __tablename__ = "sales_order_items"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    sales_order_id: Mapped[int]
    product_id: Mapped[int]
    qty_ordered: Mapped[Decimal]
    qty_dispatched: Mapped[Decimal] = mapped_column(server_default=text("0"))
    unit_price: Mapped[Decimal | None]
    __table_args__ = tenant(
        CheckConstraint("unit_price >= 0", name="ck_sales_order_items_unit_price"),
        ref("sales_order_id", "sales_orders"), ref("product_id", "products"),
        UniqueConstraint("organization_id", "sales_order_id", "product_id"),
        CheckConstraint("qty_ordered > 0"), CheckConstraint("qty_dispatched >= 0"),
        CheckConstraint("qty_dispatched <= qty_ordered"))


class Reservation(Base):
    __tablename__ = "stock_reservations"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    sales_order_item_id: Mapped[int]
    product_id: Mapped[int]
    location_id: Mapped[int]
    quantity: Mapped[Decimal]
    status: Mapped[str] = mapped_column(server_default=text("'active'"))
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(
        ref("sales_order_item_id", "sales_order_items"), ref("product_id", "products"),
        ref("location_id", "locations"), CheckConstraint("quantity > 0"),
        CheckConstraint("status IN ('active','fulfilled','released')"),
        Index("ix_reservations_active", "organization_id", "product_id", "location_id",
              postgresql_where=text("status = 'active'")))


class Dispatch(Base):
    __tablename__ = "dispatches"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    dispatch_number: Mapped[str]
    sales_order_id: Mapped[int]
    created_by: Mapped[int]
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(
        UniqueConstraint("organization_id", "dispatch_number"), ref("sales_order_id", "sales_orders"),
        ref("created_by", "users"))


class DispatchItem(Base):
    __tablename__ = "dispatch_items"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    dispatch_id: Mapped[int]
    sales_order_item_id: Mapped[int]
    location_id: Mapped[int]
    quantity: Mapped[Decimal]
    __table_args__ = tenant(
        ref("dispatch_id", "dispatches"), ref("sales_order_item_id", "sales_order_items"),
        ref("location_id", "locations"), CheckConstraint("quantity > 0"))


class StockCount(Base):
    __tablename__ = "stock_counts"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    count_number: Mapped[str]
    location_id: Mapped[int]
    status: Mapped[str] = mapped_column(server_default=text("'counting'"))
    created_by: Mapped[int]
    approved_by: Mapped[int | None]
    created_at: Mapped[datetime] = created()
    __table_args__ = tenant(
        UniqueConstraint("organization_id", "count_number"), ref("location_id", "locations"),
        ref("created_by", "users"), ref("approved_by", "users"),
        CheckConstraint("status IN ('counting','submitted','approved','cancelled')"),
        Index("uq_open_count_per_location", "organization_id", "location_id", unique=True,
              postgresql_where=text("status IN ('counting','submitted')")))


class StockCountItem(Base):
    __tablename__ = "stock_count_items"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    stock_count_id: Mapped[int]
    product_id: Mapped[int]
    system_qty: Mapped[Decimal]
    counted_qty: Mapped[Decimal | None]
    variance: Mapped[Decimal | None] = mapped_column(QTY, Computed("counted_qty - system_qty", persisted=True))
    __table_args__ = tenant(
        ref("stock_count_id", "stock_counts"), ref("product_id", "products"),
        UniqueConstraint("organization_id", "stock_count_id", "product_id"), CheckConstraint("counted_qty >= 0"))


class WriteOffRequest(Base):
    """Stock someone wants to write off; nothing changes until it is approved."""
    __tablename__ = "write_off_requests"
    id: Mapped[int] = pk()
    organization_id: Mapped[int] = org_fk()
    product_id: Mapped[int]
    location_id: Mapped[int]
    kind: Mapped[str]
    quantity: Mapped[Decimal]
    reason: Mapped[str]
    status: Mapped[str] = mapped_column(server_default=text("'pending'"))
    request_key: Mapped[str]
    requested_by: Mapped[int]
    decided_by: Mapped[int | None]
    created_at: Mapped[datetime] = created()
    decided_at: Mapped[datetime | None]
    __table_args__ = tenant(
        ref("product_id", "products"), ref("location_id", "locations"),
        ref("requested_by", "users"), ref("decided_by", "users"),
        UniqueConstraint("organization_id", "request_key", "product_id"),
        CheckConstraint("quantity > 0"), CheckConstraint("kind IN ('damage','expiry','loss')"),
        CheckConstraint("status IN ('pending','approved','rejected')"),
        Index("ix_writeoffs_status", "organization_id", "status"))
