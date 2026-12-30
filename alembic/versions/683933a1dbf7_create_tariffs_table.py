"""create tariffs table

Revision ID: 683933a1dbf7
Revises: f7c6f7e0a337
"""

import sqlalchemy as sa

from alembic import op

revision = "683933a1dbf7"
down_revision = "f7c6f7e0a337"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tariffs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("rate_per_kwh", sa.Numeric(10, 2), nullable=False),
        sa.Column("tariff_type", sa.String(length=30), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "is_deleted",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "deleted_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.CheckConstraint(
            "rate_per_kwh >= 0",
            name="ck_tariffs_rate_nonnegative",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index("ix_tariffs_id", "tariffs", ["id"], unique=False)
    op.create_index(
        "ix_tariffs_tariff_type",
        "tariffs",
        ["tariff_type"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_tariffs_tariff_type", table_name="tariffs")
    op.drop_index("ix_tariffs_id", table_name="tariffs")
    op.drop_table("tariffs")
