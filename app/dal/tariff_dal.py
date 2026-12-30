from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.interface.repositories.tariff_repository_interface import (
    TariffRepositoryInterface,
)
from app.models.tariff import Tariff
from app.schemas.tariff_schema import TariffCreate, TariffUpdate


class TariffDAL(TariffRepositoryInterface):
    """SQLAlchemy implementation of the tariff repository."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, tariff_data: TariffCreate) -> Tariff:
        """Create and persist a tariff."""
        tariff = Tariff(**tariff_data.model_dump())

        try:
            self.db.add(tariff)
            self.db.commit()
            self.db.refresh(tariff)
            return tariff
        except Exception:
            self.db.rollback()
            raise

    def get_all(self) -> list[Tariff]:
        """Retrieve all tariffs that have not been deleted."""
        statement = (
            select(Tariff).where(Tariff.is_deleted.is_(False)).order_by(Tariff.id)
        )
        return list(self.db.scalars(statement).all())

    def get_by_id(self, tariff_id: int) -> Tariff | None:
        """Retrieve a tariff by ID if it has not been deleted."""
        statement = select(Tariff).where(
            Tariff.id == tariff_id,
            Tariff.is_deleted.is_(False),
        )
        return self.db.scalar(statement)

    def update(
        self,
        tariff: Tariff,
        tariff_data: TariffUpdate,
    ) -> Tariff:
        """Update an existing tariff."""
        update_data = tariff_data.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(tariff, field, value)

        try:
            self.db.commit()
            self.db.refresh(tariff)
            return tariff
        except Exception:
            self.db.rollback()
            raise

    def delete(self, tariff: Tariff) -> None:
        """Soft-delete a tariff without removing its database record."""
        try:
            tariff.is_deleted = True
            tariff.is_active = False
            tariff.deleted_at = datetime.now(UTC)

            self.db.commit()
            self.db.refresh(tariff)
        except Exception:
            self.db.rollback()
            raise

    def deactivate_deleted_tariffs(self) -> int:
        """Mark previously soft-deleted tariffs as inactive."""
        try:
            statement = select(Tariff).where(
                Tariff.is_deleted.is_(True),
                Tariff.is_active.is_(True),
            )
            tariffs = self.db.scalars(statement).all()

            for tariff in tariffs:
                tariff.is_active = False

            self.db.commit()
            return len(tariffs)
        except Exception:
            self.db.rollback()
            raise
