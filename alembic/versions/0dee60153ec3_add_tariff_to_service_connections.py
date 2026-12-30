"""add tariff to service connections

Revision ID: 0dee60153ec3
Revises: 9eecd71091c6

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0dee60153ec3"
down_revision: str | Sequence[str] | None = "9eecd71091c6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Add tariff_id as nullable initially.
    op.add_column(
        "service_connections",
        sa.Column("tariff_id", sa.Integer(), nullable=True),
    )

    # 2. Create foreign key to tariffs table.
    op.create_foreign_key(
        "fk_service_connections_tariff_id_tariffs",
        "service_connections",
        "tariffs",
        ["tariff_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    # 3. Assign the existing domestic tariff (ID 1)
    # to all existing service connections.
    op.execute("UPDATE service_connections SET tariff_id = 1 WHERE tariff_id IS NULL")
    # 4. Make tariff_id mandatory.
    op.alter_column(
        "service_connections",
        "tariff_id",
        existing_type=sa.Integer(),
        nullable=False,
    )
    # 5. Create an index for tariff_id.
    op.create_index(
        "ix_service_connections_tariff_id",
        "service_connections",
        ["tariff_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_service_connections_tariff_id",
        table_name="service_connections",
    )
    op.drop_constraint(
        "fk_service_connections_tariff_id_tariffs",
        "service_connections",
        type_="foreignkey",
    )
    op.drop_column("service_connections", "tariff_id")
