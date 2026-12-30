from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select, union_all
from sqlalchemy.orm import Session

from app.models.live_meter_reading import LiveMeterReading
from app.models.meter_reading import MeterReading


class LiveConsumptionDAL:
    """Database operations for historical and live consumption aggregation."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _get_combined_readings(self) -> Any:
        """Combine historical and live readings without mixing their tables."""

        historical_query = select(
            MeterReading.meter_id.label("meter_id"),
            MeterReading.reading_timestamp.label("reading_timestamp"),
            MeterReading.energy_kwh.label("energy_kwh"),
        ).where(MeterReading.reading_source == "historical")

        live_query = select(
            LiveMeterReading.meter_id.label("meter_id"),
            LiveMeterReading.reading_timestamp.label("reading_timestamp"),
            LiveMeterReading.energy_kwh.label("energy_kwh"),
        )

        return union_all(historical_query, live_query).subquery()

    def get_daily_consumption(
        self,
        start_datetime: datetime,
        end_datetime: datetime,
    ) -> list[dict[str, Any]]:
        """Calculate daily consumption for each meter."""

        readings = self._get_combined_readings()

        consumption_date = func.date(readings.c.reading_timestamp)

        statement = (
            select(
                readings.c.meter_id,
                consumption_date.label("consumption_date"),
                func.sum(readings.c.energy_kwh).label("total_consumption_kwh"),
            )
            .where(
                readings.c.reading_timestamp >= start_datetime,
                readings.c.reading_timestamp < end_datetime,
            )
            .group_by(
                readings.c.meter_id,
                consumption_date,
            )
            .order_by(
                readings.c.meter_id,
                consumption_date,
            )
        )

        rows = self.db.execute(statement).all()

        return [
            {
                "meter_id": row.meter_id,
                "date": row.consumption_date,
                "total_consumption_kwh": Decimal(str(row.total_consumption_kwh)),
            }
            for row in rows
        ]

    def get_monthly_consumption(
        self,
        start_datetime: datetime,
        end_datetime: datetime,
    ) -> list[dict[str, Any]]:
        """Calculate monthly consumption for each meter."""

        readings = self._get_combined_readings()

        consumption_month = func.date_trunc(
            "month",
            readings.c.reading_timestamp,
        )

        statement = (
            select(
                readings.c.meter_id,
                consumption_month.label("consumption_month"),
                func.sum(readings.c.energy_kwh).label("total_consumption_kwh"),
            )
            .where(
                readings.c.reading_timestamp >= start_datetime,
                readings.c.reading_timestamp < end_datetime,
            )
            .group_by(
                readings.c.meter_id,
                consumption_month,
            )
            .order_by(
                readings.c.meter_id,
                consumption_month,
            )
        )

        rows = self.db.execute(statement).all()

        return [
            {
                "meter_id": row.meter_id,
                "month": row.consumption_month.date(),
                "total_consumption_kwh": Decimal(str(row.total_consumption_kwh)),
            }
            for row in rows
        ]
