from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.cleaned_monthly_consumption import (
    CleanedMonthlyConsumption,
)
from app.models.live_meter_reading import LiveMeterReading


class ForecastDAL:
    """Retrieve cleaned historical and live consumption data for forecasting."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_monthly_consumption_by_meter(
        self,
        meter_id: int,
    ) -> list[CleanedMonthlyConsumption]:
        """Get monthly historical consumption in chronological order."""

        return (
            self.db.query(CleanedMonthlyConsumption)
            .filter(
                CleanedMonthlyConsumption.meter_id == meter_id,
            )
            .order_by(
                CleanedMonthlyConsumption.month_start.asc(),
            )
            .all()
        )

    def get_current_month_live_consumption(
        self,
        meter_id: int,
        start_datetime: datetime,
        end_datetime: datetime,
    ) -> float:
        """Get total live consumption for a meter within a date range."""

        result = (
            self.db.query(
                func.sum(LiveMeterReading.energy_kwh),
            )
            .filter(
                LiveMeterReading.meter_id == meter_id,
                LiveMeterReading.reading_timestamp >= start_datetime,
                LiveMeterReading.reading_timestamp < end_datetime,
            )
            .scalar()
        )

        return float(result or 0.0)
