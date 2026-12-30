import calendar
from datetime import date, datetime
from decimal import Decimal
from typing import cast

import pandas as pd
from fastapi import HTTPException, status
from sklearn.ensemble import RandomForestRegressor

from app.dal.forecast_dal import ForecastDAL
from app.interface.repositories.meter_repository_interface import (
    MeterRepositoryInterface,
)
from app.interface.repositories.service_connection_repository_interface import (
    ServiceConnectionRepositoryInterface,
)
from app.interface.repositories.tariff_repository_interface import (
    TariffRepositoryInterface,
)
from app.services.bill_service import BillService


class ForecastService:
    """Handle electricity consumption forecasting."""

    def __init__(
        self,
        forecast_dal: ForecastDAL,
        model: RandomForestRegressor,
        meter_repository: MeterRepositoryInterface,
        service_connection_repository: ServiceConnectionRepositoryInterface,
        tariff_repository: TariffRepositoryInterface,
        bill_service: BillService,
    ) -> None:
        self.forecast_dal = forecast_dal
        self.model = model
        self.meter_repository = meter_repository
        self.service_connection_repository = service_connection_repository
        self.tariff_repository = tariff_repository
        self.bill_service = bill_service

    def predict_next_month(self, meter_id: int) -> dict:
        """Predict next month's electricity consumption for a meter."""

        records = self.forecast_dal.get_monthly_consumption_by_meter(meter_id)

        if len(records) < 12:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least twelve months of consumption data are required.",
            )

        latest_records = records[-12:]

        # Convert SQLAlchemy Date typing to Python date for Mypy.
        latest_month = cast(date, latest_records[-1].month_start)

        # Validate that the latest twelve records are consecutive months.
        for index in range(1, len(latest_records)):
            previous_month = cast(
                date,
                latest_records[index - 1].month_start,
            )
            current_month = cast(
                date,
                latest_records[index].month_start,
            )

            month_difference = (
                (current_month.year - previous_month.year) * 12
                + current_month.month
                - previous_month.month
            )

            if month_difference != 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "The latest twelve months of consumption data are incomplete."
                    ),
                )

        # Features must match the training feature order.
        feature_columns = [
            "meter_id",
            "current_month_consumption",
            "lag_1",
            "lag_2",
            "lag_3",
            "target_month",
            "lag_12",
            "has_lag_12",
        ]

        # Calculate the next forecast month.
        if latest_month.month == 12:
            forecast_month = date(latest_month.year + 1, 1, 1)
        else:
            forecast_month = date(
                latest_month.year,
                latest_month.month + 1,
                1,
            )

        # Prepare the eight model input features.
        features = {
            "meter_id": meter_id,
            "current_month_consumption": float(
                latest_records[-1].monthly_consumption_kwh
            ),
            "lag_1": float(latest_records[-2].monthly_consumption_kwh),
            "lag_2": float(latest_records[-3].monthly_consumption_kwh),
            "lag_3": float(latest_records[-4].monthly_consumption_kwh),
            "target_month": forecast_month.month,
            "lag_12": float(latest_records[-12].monthly_consumption_kwh),
            "has_lag_12": 1,
        }

        input_data = pd.DataFrame(
            [features],
            columns=feature_columns,
        )

        prediction = float(self.model.predict(input_data)[0])

        return {
            "meter_id": meter_id,
            "last_consumption_month": latest_month,
            "forecast_month": forecast_month,
            "predicted_consumption_kwh": round(max(prediction, 0.0), 3),
        }

    def predict_next_month_bill(self, meter_id: int) -> dict:
        """Predict next month's electricity consumption and estimated bill."""

        forecast = self.predict_next_month(meter_id)

        meter = self.meter_repository.get_by_id(meter_id)

        if not meter:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meter not found.",
            )

        connection = self.service_connection_repository.get_by_id(
            meter.service_connection_id
        )

        if not connection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Service connection not found.",
            )

        if connection.status != "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot predict a bill for an inactive service connection.",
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
                detail="Cannot predict a bill using an inactive tariff.",
            )

        predicted_consumption = Decimal(str(forecast["predicted_consumption_kwh"]))

        predicted_amount = self.bill_service._calculate_bill_amount(
            predicted_consumption,
            tariff,
        )

        return {
            **forecast,
            "predicted_bill_amount": float(predicted_amount),
        }

    def predict_month_end_consumption(self, meter_id: int) -> dict:
        """Project current month's total consumption using live readings."""

        today = date.today()

        start_datetime = datetime(today.year, today.month, 1)

        total_days = calendar.monthrange(today.year, today.month)[1]

        end_datetime = datetime(
            today.year,
            today.month,
            total_days,
        ) + pd.Timedelta(days=1)

        actual_consumption = self.forecast_dal.get_current_month_live_consumption(
            meter_id,
            start_datetime,
            end_datetime,
        )

        elapsed_days = today.day
        remaining_days = total_days - elapsed_days

        average_daily_consumption = (
            actual_consumption / elapsed_days if elapsed_days > 0 else 0.0
        )

        projected_remaining_consumption = average_daily_consumption * remaining_days

        projected_month_total = actual_consumption + projected_remaining_consumption

        return {
            "meter_id": meter_id,
            "month": start_datetime.date(),
            "actual_consumption_kwh": round(actual_consumption, 3),
            "elapsed_days": elapsed_days,
            "remaining_days": remaining_days,
            "average_daily_consumption_kwh": round(average_daily_consumption, 3),
            "projected_remaining_consumption_kwh": round(
                projected_remaining_consumption, 3
            ),
            "projected_month_total_kwh": round(projected_month_total, 3),
        }

    def predict_current_month_adjusted_consumption(
        self,
        meter_id: int,
    ) -> dict:
        """Blend historical ML forecast with the current live projection."""

        ml_forecast = self.predict_next_month(meter_id)
        live_projection = self.predict_month_end_consumption(meter_id)

        forecast_month = ml_forecast["forecast_month"]
        live_month = live_projection["month"]

        if forecast_month != live_month:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Historical forecast month and live projection month "
                    "must match to calculate an adjusted forecast."
                ),
            )

        elapsed_days = live_projection["elapsed_days"]
        total_days = calendar.monthrange(
            live_month.year,
            live_month.month,
        )[1]

        # Give 60% weight to live projection
        alpha = 0.60

        ml_consumption = ml_forecast["predicted_consumption_kwh"]
        live_consumption = live_projection["projected_month_total_kwh"]

        adjusted_consumption = (1 - alpha) * ml_consumption + alpha * live_consumption

        return {
            "meter_id": meter_id,
            "forecast_month": forecast_month,
            "ml_predicted_consumption_kwh": round(ml_consumption, 3),
            "live_projected_consumption_kwh": round(live_consumption, 3),
            "elapsed_days": elapsed_days,
            "total_days": total_days,
            "live_projection_weight": round(alpha, 4),
            "adjusted_consumption_kwh": round(adjusted_consumption, 3),
        }
