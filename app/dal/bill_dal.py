from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.interface.repositories.bill_repository_interface import (
    BillRepositoryInterface,
)
from app.models.bill import Bill


class BillDAL(BillRepositoryInterface):
    """Implement database operations for bills."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        service_connection_id: int,
        billing_month: date,
        total_consumption_kwh: Decimal,
        total_amount: Decimal,
    ) -> Bill:
        bill = Bill(
            service_connection_id=service_connection_id,
            billing_month=billing_month,
            total_consumption_kwh=total_consumption_kwh,
            total_amount=total_amount,
        )
        self.db.add(bill)
        self.db.commit()
        self.db.refresh(bill)
        return bill

    def get_by_id(self, bill_id: int) -> Bill | None:
        return self.db.query(Bill).filter(Bill.id == bill_id).first()

    def get_by_connection_and_month(
        self,
        service_connection_id: int,
        billing_month: date,
    ) -> Bill | None:
        return (
            self.db.query(Bill)
            .filter(
                Bill.service_connection_id == service_connection_id,
                Bill.billing_month == billing_month,
            )
            .first()
        )
