"""Prices on order lines and a recovery code for forgotten passwords."""
import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

TABLES = ("purchase_order_items", "sales_order_items")


def upgrade() -> None:
    for table in TABLES:  # empty means "not priced", so existing orders stay as they were
        op.add_column(table, sa.Column("unit_price", sa.Numeric(18, 4), nullable=True))
        op.create_check_constraint(f"ck_{table}_unit_price", table, "unit_price >= 0")
    op.add_column("users", sa.Column("recovery_hash", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "recovery_hash")
    for table in TABLES:
        op.drop_constraint(f"ck_{table}_unit_price", table, type_="check")
        op.drop_column(table, "unit_price")
