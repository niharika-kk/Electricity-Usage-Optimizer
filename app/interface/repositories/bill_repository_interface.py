from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal

from app.models.bill import Bill


class BillRepositoryInterface(ABC):
    """Define database operations for bills."""

    @abstractmethod
    def create(
        self,
        service_connection_id: int,
        billing_month: date,
        total_consumption_kwh: Decimal,
        total_amount: Decimal,
    ) -> Bill:
        """Create a bill for a service connection."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, bill_id: int) -> Bill | None:
        """Find a bill by its ID."""
        raise NotImplementedError

    @abstractmethod
    def get_by_connection_and_month(
        self,
        service_connection_id: int,
        billing_month: date,
    ) -> Bill | None:
        """Find a bill for a connection and billing month."""
        raise NotImplementedError
