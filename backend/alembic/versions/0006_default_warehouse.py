"""Every company gets a locked Default warehouse with one Default location and no capacity limit."""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("warehouses", sa.Column("is_default", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.create_index("uq_one_default_warehouse", "warehouses", ["organization_id"], unique=True,
                    postgresql_where=sa.text("is_default"))
    # Companies that already exist. Their current warehouses and stock are not touched.
    op.execute("""
        INSERT INTO warehouses (organization_id, code, name, is_default)
        SELECT o.id, CASE WHEN EXISTS (SELECT 1 FROM warehouses w WHERE w.organization_id = o.id AND w.code = 'DEFAULT')
                          THEN 'DEFAULT-' || o.id ELSE 'DEFAULT' END, 'Default warehouse', true
        FROM organizations o""")
    op.execute("""
        INSERT INTO locations (organization_id, warehouse_id, code, name)
        SELECT organization_id, id, 'DEFAULT', 'Default location' FROM warehouses WHERE is_default""")


def downgrade() -> None:
    # The warehouse may hold stock by now, so it stays as an ordinary warehouse.
    op.drop_index("uq_one_default_warehouse", table_name="warehouses")
    op.drop_column("warehouses", "is_default")
