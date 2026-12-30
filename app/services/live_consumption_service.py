from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.dal.live_consumption_dal import LiveConsumptionDAL


class LiveConsumptionService:
    """Service for retrieving combined historical and live consumption."""

    def __init__(self, db: Session) -> None:
        self.dal = LiveConsumptionDAL(db)

    @staticmethod
    def _validate_date_range(
        start_datetime: datetime,
        end_datetime: datetime,
    ) -> None:
        if start_datetime >= end_datetime:
            raise ValueError("Start datetime must be earlier than end datetime.")

    def get_daily_consumption(
        self,
        start_datetime: datetime,
        end_datetime: datetime,
    ) -> list[dict[str, Any]]:
        """Get daily consumption from historical and live readings."""
        self._validate_date_range(start_datetime, end_datetime)

        return self.dal.get_daily_consumption(
            start_datetime,
            end_datetime,
        )

    def get_monthly_consumption(
        self,
        start_datetime: datetime,
        end_datetime: datetime,
    ) -> list[dict[str, Any]]:
        """Get monthly consumption from historical and live readings."""
        self._validate_date_range(start_datetime, end_datetime)

        return self.dal.get_monthly_consumption(
            start_datetime,
            end_datetime,
        )

    def compare_daily_consumption(self) -> list[dict[str, Any]]:
        """Compare today's and yesterday's consumption for the same period."""

        india_tz = ZoneInfo("Asia/Kolkata")
        now = datetime.now(india_tz)

        today_start = now.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        ).replace(tzinfo=None)

        current_boundary = now.replace(
            minute=(now.minute // 15) * 15,
            second=0,
            microsecond=0,
        ).replace(tzinfo=None)

        yesterday_start = today_start - timedelta(days=1)
        yesterday_end = current_boundary - timedelta(days=1)

        today_data = self.dal.get_daily_consumption(
            today_start,
            current_boundary,
        )

        yesterday_data = self.dal.get_daily_consumption(
            yesterday_start,
            yesterday_end,
        )

        yesterday_by_meter = {
            row["meter_id"]: row["total_consumption_kwh"] for row in yesterday_data
        }

        comparisons = []

        for row in today_data:
            meter_id = row["meter_id"]
            today_consumption = row["total_consumption_kwh"]
            yesterday_consumption = yesterday_by_meter.get(
                meter_id,
                Decimal("0"),
            )

            difference = today_consumption - yesterday_consumption

            percentage_change = (
                (difference / yesterday_consumption) * Decimal("100")
                if yesterday_consumption > 0
                else None
            )

            comparisons.append(
                {
                    "meter_id": meter_id,
                    "today_consumption_kwh": today_consumption,
                    "yesterday_consumption_kwh": yesterday_consumption,
                    "difference_kwh": difference,
                    "percentage_change": percentage_change,
                }
            )

        return comparisons
