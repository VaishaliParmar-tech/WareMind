"""How much capacity one unit of a product takes."""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("space_per_unit", sa.Numeric(18, 4), server_default=sa.text("1"), nullable=False))
    op.create_check_constraint("products_space_per_unit_check", "products", "space_per_unit > 0")


def downgrade() -> None:
    op.drop_column("products", "space_per_unit")
