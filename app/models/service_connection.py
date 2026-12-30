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


class ServiceConnection(Base):
    """Represents an electricity supply connection for a property."""

    __tablename__ = "service_connections"

    __table_args__ = (
        UniqueConstraint(
            "consumer_number",
            name="uq_service_connections_consumer_number",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    tariff_id: Mapped[int] = mapped_column(
        ForeignKey("tariffs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    consumer_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    service_address: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    connection_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="domestic",
        server_default="domestic",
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

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
