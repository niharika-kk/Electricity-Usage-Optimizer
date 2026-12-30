from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MeterReading(Base):
    """Represents electricity consumed during a meter-reading interval."""

    __tablename__ = "meter_readings"

    __table_args__ = (
        UniqueConstraint(
            "meter_id",
            "reading_timestamp",
            name="uq_meter_readings_meter_timestamp",
        ),
        CheckConstraint(
            "energy_kwh >= 0",
            name="ck_meter_readings_energy_nonnegative",
        ),
        CheckConstraint(
            "avg_voltage IS NULL OR avg_voltage >= 0",
            name="ck_meter_readings_voltage_nonnegative",
        ),
        CheckConstraint(
            "avg_current IS NULL OR avg_current >= 0",
            name="ck_meter_readings_current_nonnegative",
        ),
        CheckConstraint(
            "frequency_hz IS NULL OR frequency_hz >= 0",
            name="ck_meter_readings_frequency_nonnegative",
        ),
        CheckConstraint(
            "reading_source IN ('historical', 'simulated_live')",
            name="ck_meter_readings_source_valid",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    meter_id: Mapped[int] = mapped_column(
        ForeignKey("meters.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    reading_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
    )

    energy_kwh: Mapped[Decimal] = mapped_column(
        Numeric(12, 6),
        nullable=False,
    )

    reading_source: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="historical",
        server_default="historical",
    )

    avg_voltage: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 3),
        nullable=True,
    )

    avg_current: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 3),
        nullable=True,
    )

    frequency_hz: Mapped[Decimal | None] = mapped_column(
        Numeric(8, 3),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
