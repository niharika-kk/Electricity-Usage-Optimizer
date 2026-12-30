from sqlalchemy import (
    BigInteger,
    Date,
    ForeignKey,
    Numeric,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class CleanedMonthlyConsumption(Base):
    __tablename__ = "cleaned_monthly_consumption"

    __table_args__ = (
        UniqueConstraint(
            "meter_id",
            "month_start",
            name="uq_cleaned_monthly_meter_month",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        index=True,
    )

    meter_id: Mapped[int] = mapped_column(
        ForeignKey("meters.id"),
        nullable=False,
    )

    month_start: Mapped[Date] = mapped_column(
        Date,
        nullable=False,
    )

    monthly_consumption_kwh: Mapped[float] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )
