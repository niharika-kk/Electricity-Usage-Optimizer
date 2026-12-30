"""create meter readings table

Revision ID: 899aced0283b
Revises: 683933a1dbf7
"""

import sqlalchemy as sa

from alembic import op

revision = "899aced0283b"
down_revision = "683933a1dbf7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "meter_readings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("meter_id", sa.String(length=50), nullable=False),
        sa.Column("reading_timestamp", sa.DateTime(timezone=False), nullable=False),
        sa.Column("energy_kwh", sa.Numeric(12, 6), nullable=False),
        sa.Column("avg_voltage", sa.Numeric(10, 3), nullable=False),
        sa.Column("avg_current", sa.Numeric(10, 3), nullable=False),
        sa.Column("frequency_hz", sa.Numeric(8, 3), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "energy_kwh >= 0",
            name="ck_meter_readings_energy_nonnegative",
        ),
        sa.CheckConstraint(
            "avg_voltage >= 0",
            name="ck_meter_readings_voltage_nonnegative",
        ),
        sa.CheckConstraint(
            "avg_current >= 0",
            name="ck_meter_readings_current_nonnegative",
        ),
        sa.CheckConstraint(
            "frequency_hz >= 0",
            name="ck_meter_readings_frequency_nonnegative",
        ),
        sa.UniqueConstraint(
            "meter_id",
            "reading_timestamp",
            name="uq_meter_readings_meter_timestamp",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_meter_readings_id",
        "meter_readings",
        ["id"],
        unique=False,
    )
    op.create_index(
        "ix_meter_readings_meter_id",
        "meter_readings",
        ["meter_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_meter_readings_meter_id",
        table_name="meter_readings",
    )
    op.drop_index(
        "ix_meter_readings_id",
        table_name="meter_readings",
    )
    op.drop_table("meter_readings")
