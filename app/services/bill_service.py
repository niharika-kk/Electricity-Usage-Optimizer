from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status

from app.interface.repositories.bill_repository_interface import (
    BillRepositoryInterface,
)
from app.interface.repositories.meter_reading_repository_interface import (
    MeterReadingRepositoryInterface,
)
from app.interface.repositories.meter_repository_interface import (
    MeterRepositoryInterface,
)
from app.interface.repositories.service_connection_repository_interface import (
    ServiceConnectionRepositoryInterface,
)
from app.interface.repositories.tariff_repository_interface import (
    TariffRepositoryInterface,
)
from app.interface.services.bill_service_interface import (
    BillServiceInterface,
)
from app.models.tariff import Tariff
from app.schemas.bill_schema import BillResponse


class BillService(BillServiceInterface):
    """Handle monthly electricity bill calculation and generation."""

    def __init__(
        self,
        bill_repository: BillRepositoryInterface,
        service_connection_repository: ServiceConnectionRepositoryInterface,
        tariff_repository: TariffRepositoryInterface,
        meter_repository: MeterRepositoryInterface,
        meter_reading_repository: MeterReadingRepositoryInterface,
    ) -> None:
        self.bill_repository = bill_repository
        self.service_connection_repository = service_connection_repository
        self.tariff_repository = tariff_repository
        self.meter_repository = meter_repository
        self.meter_reading_repository = meter_reading_repository

    def _calculate_monthly_consumption(
        self,
        service_connection_id: int,
        billing_month: date,
    ) -> Decimal:
        """Calculate monthly consumption across all connected meters."""

        start_datetime = datetime.combine(billing_month, time.min)

        if billing_month.month == 12:
            next_month = date(billing_month.year + 1, 1, 1)
        else:
            next_month = date(
                billing_month.year,
                billing_month.month + 1,
                1,
            )

        end_datetime = datetime.combine(next_month, time.min)

        expected_readings = (next_month - billing_month).days * 96

        meters = self.meter_repository.get_all_by_service_connection_id(
            service_connection_id
        )

        if not meters:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No meters found for this service connection.",
            )

        total_consumption = Decimal("0")

        for meter in meters:
            readings = self.meter_reading_repository.get_by_meter_and_date_range(
                meter.id,
                start_datetime,
                end_datetime,
            )

            if len(readings) != expected_readings:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Incomplete readings for meter {meter.id}. "
                        f"Expected {expected_readings}, "
                        f"but found {len(readings)}."
                    ),
                )

            for index in range(1, len(readings)):
                time_difference = (
                    readings[index].reading_timestamp
                    - readings[index - 1].reading_timestamp
                )

                if time_difference != timedelta(minutes=15):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Missing or duplicate reading interval "
                            f"for meter {meter.id}."
                        ),
                    )

            for reading in readings:
                total_consumption += reading.energy_kwh

        if total_consumption == Decimal("0"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No electricity readings found for this billing month.",
            )

        return total_consumption

    def _calculate_bill_amount(
        self,
        consumption: Decimal,
        tariff: Tariff,
    ) -> Decimal:
        """Calculate electricity charges using progressive tariff slabs."""

        slab1_limit = Decimal(tariff.slab1_limit)
        slab2_limit = Decimal(tariff.slab2_limit)

        slab1_rate = Decimal(str(tariff.slab1_rate))
        slab2_rate = Decimal(str(tariff.slab2_rate))
        slab3_rate = Decimal(str(tariff.slab3_rate))

        if consumption <= slab1_limit:
            amount = consumption * slab1_rate

        elif consumption <= slab2_limit:
            amount = slab1_limit * slab1_rate + (consumption - slab1_limit) * slab2_rate

        else:
            amount = (
                slab1_limit * slab1_rate
                + (slab2_limit - slab1_limit) * slab2_rate
                + (consumption - slab2_limit) * slab3_rate
            )

        return amount.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    def generate_bill(
        self,
        service_connection_id: int,
        billing_month: date,
    ) -> BillResponse:
        """Generate a monthly electricity bill."""

        if billing_month.day != 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Billing month must start on the first day of the month.",
            )

        existing_bill = self.bill_repository.get_by_connection_and_month(
            service_connection_id,
            billing_month,
        )

        if existing_bill:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A bill already exists for this service connection and month.",
            )

        connection = self.service_connection_repository.get_by_id(service_connection_id)

        if not connection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Service connection not found.",
            )

        if connection.status != "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot generate a bill for an inactive service connection.",
            )

        tariff = self.tariff_repository.get_by_id(connection.tariff_id)

        if not tariff:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tariff not found.",
            )

        if not tariff.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot generate a bill using an inactive tariff.",
            )

        consumption = self._calculate_monthly_consumption(
            service_connection_id,
            billing_month,
        )

        amount = self._calculate_bill_amount(consumption, tariff)

        bill = self.bill_repository.create(
            service_connection_id=service_connection_id,
            billing_month=billing_month,
            total_consumption_kwh=consumption,
            total_amount=amount,
        )

        return BillResponse.model_validate(bill)

    def get_bill_for_month(
        self,
        service_connection_id: int,
        year: int,
        month: int,
    ) -> BillResponse:
        """Retrieve an existing bill for a completed billing month."""

        try:
            billing_month = date(year, month, 1)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid year or month.",
            ) from None

        current_month = datetime.now(ZoneInfo("Asia/Kolkata")).date().replace(day=1)

        if billing_month >= current_month:
            raise HTTPException(
                status_code=400,
                detail="Bills are available only for completed months.",
            )

        bill = self.bill_repository.get_by_connection_and_month(
            service_connection_id,
            billing_month,
        )

        if not bill:
            raise HTTPException(
                status_code=404,
                detail=f"No bill found for {billing_month.strftime('%B %Y')}.",
            )

        return BillResponse.model_validate(bill)

    def get_bill(self, bill_id: int) -> BillResponse:
        """Retrieve a bill by its ID."""

        bill = self.bill_repository.get_by_id(bill_id)

        if not bill:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Bill not found.",
            )

        return BillResponse.model_validate(bill)
