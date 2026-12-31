"""Warehouse capacity, shared between its main location and the other locations."""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("warehouses", sa.Column("capacity", sa.Numeric(18, 4), nullable=True))
    op.add_column("locations", sa.Column("capacity", sa.Numeric(18, 4), nullable=True))
    op.add_column("locations", sa.Column("is_main", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.create_check_constraint("warehouses_capacity_check", "warehouses", "capacity > 0")
    op.create_check_constraint("locations_capacity_check", "locations", "capacity >= 0")


def downgrade() -> None:
    op.drop_column("locations", "is_main")
    op.drop_column("locations", "capacity")
    op.drop_column("warehouses", "capacity")
