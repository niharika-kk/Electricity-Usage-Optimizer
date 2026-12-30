from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Meter(Base):
    """Represents a physical or simulated electricity meter."""

    __tablename__ = "meters"

    __table_args__ = (
        UniqueConstraint(
            "meter_number",
            name="uq_meters_meter_number",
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

    meter_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    installed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        server_default="active",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
