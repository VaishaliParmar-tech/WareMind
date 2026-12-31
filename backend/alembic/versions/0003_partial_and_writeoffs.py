"""Partial dispatch and receipt, rejected goods, write-off requests."""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

SO_CHECK = "sales_orders_status_check"
TRANSFER_ONCE = "stock_transactions_organization_id_stock_transfer_id_transa_key"


def _ref(column, table):
    return sa.ForeignKeyConstraint(["organization_id", column], [f"{table}.organization_id", f"{table}.id"])


def upgrade() -> None:
    op.drop_constraint(SO_CHECK, "sales_orders", type_="check")
    op.create_check_constraint(SO_CHECK, "sales_orders",
                               "status IN ('draft','confirmed','partially_dispatched','dispatched','cancelled')")
    # A transfer can now be received in several parts, each with its own transaction.
    op.drop_constraint(TRANSFER_ONCE, "stock_transactions", type_="unique")

    op.add_column("goods_receipt_items", sa.Column("qty_rejected", sa.Numeric(18, 4), server_default=sa.text("0"), nullable=False))
    op.add_column("goods_receipt_items", sa.Column("reject_reason", sa.Text(), nullable=True))
    op.drop_constraint("goods_receipt_items_qty_accepted_check", "goods_receipt_items", type_="check")
    op.create_check_constraint("goods_receipt_items_quantities_check", "goods_receipt_items",
                               "qty_accepted >= 0 AND qty_rejected >= 0 AND qty_accepted + qty_rejected > 0")

    op.create_table(
        "write_off_requests",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("organization_id", sa.BigInteger(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("product_id", sa.BigInteger(), nullable=False),
        sa.Column("location_id", sa.BigInteger(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("quantity", sa.Numeric(18, 4), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), server_default=sa.text("'pending'"), nullable=False),
        sa.Column("request_key", sa.Text(), nullable=False),
        sa.Column("requested_by", sa.BigInteger(), nullable=False),
        sa.Column("decided_by", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        _ref("product_id", "products"), _ref("location_id", "locations"),
        _ref("requested_by", "users"), _ref("decided_by", "users"),
        sa.UniqueConstraint("organization_id", "id"),
        sa.UniqueConstraint("organization_id", "request_key", "product_id"),
        sa.CheckConstraint("quantity > 0"),
        sa.CheckConstraint("kind IN ('damage','expiry','loss')"),
        sa.CheckConstraint("status IN ('pending','approved','rejected')"),
    )
    op.create_index("ix_writeoffs_status", "write_off_requests", ["organization_id", "status"])


def downgrade() -> None:
    op.drop_table("write_off_requests")
    op.drop_constraint("goods_receipt_items_quantities_check", "goods_receipt_items", type_="check")
    op.create_check_constraint("goods_receipt_items_qty_accepted_check", "goods_receipt_items", "qty_accepted > 0")
    op.drop_column("goods_receipt_items", "reject_reason")
    op.drop_column("goods_receipt_items", "qty_rejected")
    op.create_unique_constraint(TRANSFER_ONCE, "stock_transactions", ["organization_id", "stock_transfer_id", "transaction_type"])
    op.drop_constraint(SO_CHECK, "sales_orders", type_="check")
    op.create_check_constraint(SO_CHECK, "sales_orders", "status IN ('draft','confirmed','dispatched','cancelled')")
