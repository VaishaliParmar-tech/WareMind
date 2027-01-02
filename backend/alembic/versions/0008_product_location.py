"""Where a product is usually kept. Empty means the default location."""
import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("location_id", sa.BigInteger(), nullable=True))
    op.create_foreign_key("fk_products_location", "products", "locations",
                          ["organization_id", "location_id"], ["organization_id", "id"])


def downgrade() -> None:
    op.drop_constraint("fk_products_location", "products", type_="foreignkey")
    op.drop_column("products", "location_id")
