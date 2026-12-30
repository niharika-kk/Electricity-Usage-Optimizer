from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Bill(Base):
    """Represents a monthly electricity bill for a service connection."""

    __tablename__ = "bills"

    __table_args__ = (
        UniqueConstraint(
            "service_connection_id",
            "billing_month",
            name="uq_bills_connection_billing_month",
        ),
        CheckConstraint(
            "total_consumption_kwh >= 0",
            name="ck_bills_consumption_nonnegative",
        ),
        CheckConstraint(
            "total_amount >= 0",
            name="ck_bills_amount_nonnegative",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    service_connection_id: Mapped[int] = mapped_column(
        ForeignKey("service_connections.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    billing_month: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    total_consumption_kwh: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
