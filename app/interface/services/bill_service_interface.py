from abc import ABC, abstractmethod
from datetime import date

from app.schemas.bill_schema import BillResponse


class BillServiceInterface(ABC):
    @abstractmethod
    def generate_bill(
        self,
        service_connection_id: int,
        billing_month: date,
    ) -> BillResponse:
        raise NotImplementedError

    @abstractmethod
    def get_bill(self, bill_id: int) -> BillResponse:
        raise NotImplementedError

    @abstractmethod
    def get_bill_for_month(
        self,
        service_connection_id: int,
        year: int,
        month: int,
    ) -> BillResponse:
        raise NotImplementedError
