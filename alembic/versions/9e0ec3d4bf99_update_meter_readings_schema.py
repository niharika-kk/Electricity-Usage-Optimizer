"""Update meter readings schema.

Revision ID: 9e0ec3d4bf99
Revises: 2a23718b7457
Create Date: 2026-10-27 09:26:06.240309
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# Revision identifiers used by Alembic.
revision: str = "9e0ec3d4bf99"
down_revision: str | Sequence[str] | None = "2a23718b7457"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Update meter readings to reference the meters table."""

    # Remove constraints and indexes that depend on meter_id.
    op.drop_constraint(
        "uq_meter_readings_meter_timestamp",
        "meter_readings",
        type_="unique",
    )
    op.drop_index(
        "ix_meter_readings_meter_id",
        table_name="meter_readings",
    )

    # Identify the origin of each reading.
    op.add_column(
        "meter_readings",
        sa.Column(
            "reading_source",
            sa.String(length=20),
            server_default="historical",
            nullable=False,
        ),
    )

    # The table was confirmed empty before this migration.
    op.alter_column(
        "meter_readings",
        "meter_id",
        existing_type=sa.VARCHAR(length=50),
        type_=sa.Integer(),
        existing_nullable=False,
        postgresql_using="meter_id::integer",
    )

    # Electrical measurements are optional.
    op.alter_column(
        "meter_readings",
        "avg_voltage",
        existing_type=sa.NUMERIC(precision=10, scale=3),
        nullable=True,
    )
    op.alter_column(
        "meter_readings",
        "avg_current",
        existing_type=sa.NUMERIC(precision=10, scale=3),
        nullable=True,
    )
    op.alter_column(
        "meter_readings",
        "frequency_hz",
        existing_type=sa.NUMERIC(precision=8, scale=3),
        nullable=True,
    )

    # Link each reading to an existing meter.
    op.create_foreign_key(
        "fk_meter_readings_meter_id_meters",
        "meter_readings",
        "meters",
        ["meter_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    # Only allow the two supported reading sources.
    op.create_check_constraint(
        "ck_meter_readings_source_valid",
        "meter_readings",
        "reading_source IN ('historical', 'simulated_live')",
    )

    # Restore uniqueness and the lookup index.
    op.create_unique_constraint(
        "uq_meter_readings_meter_timestamp",
        "meter_readings",
        ["meter_id", "reading_timestamp"],
    )
    op.create_index(
        "ix_meter_readings_meter_id",
        "meter_readings",
        ["meter_id"],
        unique=False,
    )


def downgrade() -> None:
    """Revert the meter readings schema changes."""

    op.drop_constraint(
        "ck_meter_readings_source_valid",
        "meter_readings",
        type_="check",
    )
    op.drop_constraint(
        "fk_meter_readings_meter_id_meters",
        "meter_readings",
        type_="foreignkey",
    )
    op.drop_constraint(
        "uq_meter_readings_meter_timestamp",
        "meter_readings",
        type_="unique",
    )
    op.drop_index(
        "ix_meter_readings_meter_id",
        table_name="meter_readings",
    )

    # Restore the original required measurements.
    op.alter_column(
        "meter_readings",
        "frequency_hz",
        existing_type=sa.NUMERIC(precision=8, scale=3),
        nullable=False,
    )
    op.alter_column(
        "meter_readings",
        "avg_current",
        existing_type=sa.NUMERIC(precision=10, scale=3),
        nullable=False,
    )
    op.alter_column(
        "meter_readings",
        "avg_voltage",
        existing_type=sa.NUMERIC(precision=10, scale=3),
        nullable=False,
    )

    # Restore the original meter_id type.
    op.alter_column(
        "meter_readings",
        "meter_id",
        existing_type=sa.Integer(),
        type_=sa.VARCHAR(length=50),
        existing_nullable=False,
        postgresql_using="meter_id::varchar",
    )

    op.drop_column("meter_readings", "reading_source")

    # Restore the original uniqueness constraint and index.
    op.create_unique_constraint(
        "uq_meter_readings_meter_timestamp",
        "meter_readings",
        ["meter_id", "reading_timestamp"],
    )
    op.create_index(
        "ix_meter_readings_meter_id",
        "meter_readings",
        ["meter_id"],
        unique=False,
    )
