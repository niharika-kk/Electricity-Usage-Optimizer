from sqlalchemy import (
    BigInteger,
    Date,
    ForeignKey,
    Numeric,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class CleanedDailyConsumption(Base):
    __tablename__ = "cleaned_daily_consumption"

    __table_args__ = (
        UniqueConstraint(
            "meter_id",
            "date",
            name="uq_cleaned_daily_meter_date",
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

    date: Mapped[Date] = mapped_column(
        Date,
        nullable=False,
    )

    daily_consumption_kwh: Mapped[float] = mapped_column(
        Numeric(12, 6),
        nullable=False,
    )
