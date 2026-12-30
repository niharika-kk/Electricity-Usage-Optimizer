from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Tariff(Base):
    """Represents an electricity tariff in the database."""

    __tablename__ = "tariffs"
    __table_args__ = (
        CheckConstraint(
            "rate_per_kwh >= 0",
            name="ck_tariffs_rate_nonnegative",
        ),
        CheckConstraint(
            "slab1_limit > 0 AND slab2_limit > slab1_limit",
            name="ck_tariffs_slab_limits",
        ),
        CheckConstraint(
            "slab1_rate >= 0 AND slab2_rate >= 0 AND slab3_rate >= 0",
            name="ck_tariffs_slab_rates_nonnegative",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    rate_per_kwh: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    slab1_limit: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    slab1_rate: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    slab2_limit: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    slab2_rate: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    slab3_rate: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    tariff_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False,
    )

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
