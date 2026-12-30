"""add progressive slab fields to tariffs

Revision ID: 9eecd71091c6
Revises: 9e0ec3d4bf99
Create Date: 2026-10-29 09:09:26.001874

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9eecd71091c6"
down_revision: str | Sequence[str] | None = "9e0ec3d4bf99"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add progressive slab fields and constraints to tariffs."""

    op.add_column(
        "tariffs",
        sa.Column("slab1_limit", sa.Integer(), nullable=False),
    )
    op.add_column(
        "tariffs",
        sa.Column(
            "slab1_rate",
            sa.Numeric(precision=10, scale=2),
            nullable=False,
        ),
    )
    op.add_column(
        "tariffs",
        sa.Column("slab2_limit", sa.Integer(), nullable=False),
    )
    op.add_column(
        "tariffs",
        sa.Column(
            "slab2_rate",
            sa.Numeric(precision=10, scale=2),
            nullable=False,
        ),
    )
    op.add_column(
        "tariffs",
        sa.Column(
            "slab3_rate",
            sa.Numeric(precision=10, scale=2),
            nullable=False,
        ),
    )

    op.create_check_constraint(
        "ck_tariffs_slab_limits",
        "tariffs",
        "slab1_limit > 0 AND slab2_limit > slab1_limit",
    )

    op.create_check_constraint(
        "ck_tariffs_slab_rates_nonnegative",
        "tariffs",
        "slab1_rate >= 0 AND slab2_rate >= 0 AND slab3_rate >= 0",
    )


def downgrade() -> None:
    """Remove progressive slab fields and constraints from tariffs."""

    op.drop_constraint(
        "ck_tariffs_slab_rates_nonnegative",
        "tariffs",
        type_="check",
    )
    op.drop_constraint(
        "ck_tariffs_slab_limits",
        "tariffs",
        type_="check",
    )

    op.drop_column("tariffs", "slab3_rate")
    op.drop_column("tariffs", "slab2_rate")
    op.drop_column("tariffs", "slab2_limit")
    op.drop_column("tariffs", "slab1_rate")
    op.drop_column("tariffs", "slab1_limit")
