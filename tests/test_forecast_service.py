import calendar
from datetime import date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from app.services.forecast_service import ForecastService


@pytest.fixture
def forecast_dal():
    return Mock()


@pytest.fixture
def model():
    return Mock()


@pytest.fixture
def meter_repository():
    return Mock()


@pytest.fixture
def service_connection_repository():
    return Mock()


@pytest.fixture
def tariff_repository():
    return Mock()


@pytest.fixture
def bill_service():
    return Mock()


@pytest.fixture
def service(
    forecast_dal,
    model,
    meter_repository,
    service_connection_repository,
    tariff_repository,
    bill_service,
):
    return ForecastService(
        forecast_dal,
        model,
        meter_repository,
        service_connection_repository,
        tariff_repository,
        bill_service,
    )


@pytest.fixture
def monthly_records():
    records = []

    for month in range(1, 13):
        records.append(
            SimpleNamespace(
                month_start=date(2025, month, 1),
                monthly_consumption_kwh=100.0 + (month - 1) * 20,
            )
        )

    return records


def test_predict_next_month_success(
    service,
    forecast_dal,
    model,
    monthly_records,
):
    forecast_dal.get_monthly_consumption_by_meter.return_value = monthly_records
    model.predict.return_value = [175.5]

    result = service.predict_next_month(1)

    assert result == {
        "meter_id": 1,
        "last_consumption_month": date(2025, 12, 1),
        "forecast_month": date(2026, 1, 1),
        "predicted_consumption_kwh": 175.5,
    }

    model.predict.assert_called_once()

    input_data = model.predict.call_args.args[0]

    assert input_data.iloc[0]["meter_id"] == 1
    assert input_data.iloc[0]["current_month_consumption"] == 320.0
    assert input_data.iloc[0]["lag_1"] == 300.0
    assert input_data.iloc[0]["lag_2"] == 280.0
    assert input_data.iloc[0]["lag_3"] == 260.0
    assert input_data.iloc[0]["target_month"] == 1
    assert input_data.iloc[0]["lag_12"] == 100.0
    assert input_data.iloc[0]["has_lag_12"] == 1


def test_predict_next_month_insufficient_data(
    service,
    forecast_dal,
):
    forecast_dal.get_monthly_consumption_by_meter.return_value = [
        SimpleNamespace(
            month_start=date(2025, 1, 1),
            monthly_consumption_kwh=100.0,
        ),
        SimpleNamespace(
            month_start=date(2025, 2, 1),
            monthly_consumption_kwh=120.0,
        ),
        SimpleNamespace(
            month_start=date(2025, 3, 1),
            monthly_consumption_kwh=140.0,
        ),
    ]

    with pytest.raises(HTTPException) as exc_info:
        service.predict_next_month(1)

    assert exc_info.value.status_code == 400


def test_predict_next_month_missing_month(
    service,
    forecast_dal,
):
    forecast_dal.get_monthly_consumption_by_meter.return_value = [
        SimpleNamespace(
            month_start=date(2025, 1, 1),
            monthly_consumption_kwh=100.0,
        ),
        SimpleNamespace(
            month_start=date(2025, 2, 1),
            monthly_consumption_kwh=120.0,
        ),
        SimpleNamespace(
            month_start=date(2025, 4, 1),
            monthly_consumption_kwh=140.0,
        ),
        SimpleNamespace(
            month_start=date(2025, 5, 1),
            monthly_consumption_kwh=160.0,
        ),
    ]

    with pytest.raises(HTTPException) as exc_info:
        service.predict_next_month(1)

    assert exc_info.value.status_code == 400


def test_predict_next_month_bill_success(
    service,
    meter_repository,
    service_connection_repository,
    tariff_repository,
    bill_service,
):
    service.predict_next_month = Mock(
        return_value={
            "meter_id": 1,
            "last_consumption_month": date(2025, 4, 1),
            "forecast_month": date(2025, 5, 1),
            "predicted_consumption_kwh": 175.5,
        }
    )

    meter_repository.get_by_id.return_value = SimpleNamespace(service_connection_id=10)

    service_connection_repository.get_by_id.return_value = SimpleNamespace(
        status="active",
        tariff_id=1,
    )

    tariff_repository.get_by_id.return_value = SimpleNamespace(is_active=True)

    bill_service._calculate_bill_amount.return_value = Decimal("452.50")

    result = service.predict_next_month_bill(1)

    assert result == {
        "meter_id": 1,
        "last_consumption_month": date(2025, 4, 1),
        "forecast_month": date(2025, 5, 1),
        "predicted_consumption_kwh": 175.5,
        "predicted_bill_amount": 452.50,
    }

    bill_service._calculate_bill_amount.assert_called_once_with(
        Decimal("175.5"),
        tariff_repository.get_by_id.return_value,
    )


def test_predict_next_month_bill_meter_not_found(
    service,
    meter_repository,
):
    service.predict_next_month = Mock(
        return_value={
            "meter_id": 1,
            "last_consumption_month": date(2025, 4, 1),
            "forecast_month": date(2025, 5, 1),
            "predicted_consumption_kwh": 175.5,
        }
    )

    meter_repository.get_by_id.return_value = None

    with pytest.raises(HTTPException) as exc_info:
        service.predict_next_month_bill(1)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Meter not found."


def test_predict_next_month_bill_connection_not_found(
    service,
    meter_repository,
    service_connection_repository,
):
    service.predict_next_month = Mock(
        return_value={
            "meter_id": 1,
            "last_consumption_month": date(2025, 4, 1),
            "forecast_month": date(2025, 5, 1),
            "predicted_consumption_kwh": 175.5,
        }
    )

    meter_repository.get_by_id.return_value = SimpleNamespace(service_connection_id=10)

    service_connection_repository.get_by_id.return_value = None

    with pytest.raises(HTTPException) as exc_info:
        service.predict_next_month_bill(1)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Service connection not found."


def test_predict_next_month_bill_inactive_connection(
    service,
    meter_repository,
    service_connection_repository,
):
    service.predict_next_month = Mock(
        return_value={
            "meter_id": 1,
            "last_consumption_month": date(2025, 4, 1),
            "forecast_month": date(2025, 5, 1),
            "predicted_consumption_kwh": 175.5,
        }
    )

    meter_repository.get_by_id.return_value = SimpleNamespace(service_connection_id=10)

    service_connection_repository.get_by_id.return_value = SimpleNamespace(
        status="inactive",
        tariff_id=1,
    )

    with pytest.raises(HTTPException) as exc_info:
        service.predict_next_month_bill(1)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Cannot predict a bill for an inactive service connection."
    )


def test_predict_next_month_bill_tariff_not_found(
    service,
    meter_repository,
    service_connection_repository,
    tariff_repository,
):
    service.predict_next_month = Mock(
        return_value={
            "meter_id": 1,
            "last_consumption_month": date(2025, 4, 1),
            "forecast_month": date(2025, 5, 1),
            "predicted_consumption_kwh": 175.5,
        }
    )

    meter_repository.get_by_id.return_value = SimpleNamespace(service_connection_id=10)

    service_connection_repository.get_by_id.return_value = SimpleNamespace(
        status="active",
        tariff_id=1,
    )

    tariff_repository.get_by_id.return_value = None

    with pytest.raises(HTTPException) as exc_info:
        service.predict_next_month_bill(1)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Tariff not found."


def test_predict_next_month_bill_inactive_tariff(
    service,
    meter_repository,
    service_connection_repository,
    tariff_repository,
):
    service.predict_next_month = Mock(
        return_value={
            "meter_id": 1,
            "last_consumption_month": date(2025, 4, 1),
            "forecast_month": date(2025, 5, 1),
            "predicted_consumption_kwh": 175.5,
        }
    )

    meter_repository.get_by_id.return_value = SimpleNamespace(service_connection_id=10)

    service_connection_repository.get_by_id.return_value = SimpleNamespace(
        status="active",
        tariff_id=1,
    )

    tariff_repository.get_by_id.return_value = SimpleNamespace(is_active=False)

    with pytest.raises(HTTPException) as exc_info:
        service.predict_next_month_bill(1)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == ("Cannot predict a bill using an inactive tariff.")


def test_predict_month_end_consumption_success(
    service,
    forecast_dal,
):
    today = date.today()
    total_days = calendar.monthrange(today.year, today.month)[1]

    start_datetime = datetime(today.year, today.month, 1)
    end_datetime = datetime(
        today.year,
        today.month,
        total_days,
    ) + timedelta(days=1)

    forecast_dal.get_current_month_live_consumption.return_value = 300.0

    result = service.predict_month_end_consumption(1)

    elapsed_days = today.day
    remaining_days = total_days - elapsed_days
    average_daily = 300.0 / elapsed_days
    projected_remaining = average_daily * remaining_days
    projected_total = 300.0 + projected_remaining

    assert result == {
        "meter_id": 1,
        "month": start_datetime.date(),
        "actual_consumption_kwh": 300.0,
        "elapsed_days": elapsed_days,
        "remaining_days": remaining_days,
        "average_daily_consumption_kwh": round(average_daily, 3),
        "projected_remaining_consumption_kwh": round(projected_remaining, 3),
        "projected_month_total_kwh": round(projected_total, 3),
    }

    forecast_dal.get_current_month_live_consumption.assert_called_once_with(
        1,
        start_datetime,
        end_datetime,
    )


def test_predict_month_end_consumption_zero_readings(
    service,
    forecast_dal,
):
    forecast_dal.get_current_month_live_consumption.return_value = 0.0

    result = service.predict_month_end_consumption(1)

    today = date.today()
    total_days = calendar.monthrange(today.year, today.month)[1]

    assert result["meter_id"] == 1
    assert result["actual_consumption_kwh"] == 0.0
    assert result["average_daily_consumption_kwh"] == 0.0
    assert result["projected_remaining_consumption_kwh"] == 0.0
    assert result["projected_month_total_kwh"] == 0.0
    assert result["elapsed_days"] == today.day
    assert result["remaining_days"] == total_days - today.day


def test_predict_current_month_adjusted_consumption_success(service):
    service.predict_next_month = Mock(
        return_value={
            "meter_id": 1,
            "forecast_month": date(2026, 11, 1),
            "predicted_consumption_kwh": 140.815,
        }
    )

    service.predict_month_end_consumption = Mock(
        return_value={
            "meter_id": 1,
            "month": date(2026, 11, 1),
            "actual_consumption_kwh": 91.887,
            "elapsed_days": 23,
            "remaining_days": 7,
            "average_daily_consumption_kwh": 3.995,
            "projected_remaining_consumption_kwh": 27.966,
            "projected_month_total_kwh": 119.853,
        }
    )

    result = service.predict_current_month_adjusted_consumption(1)

    expected_alpha = 0.60
    expected_adjusted = (1 - expected_alpha) * 140.815 + expected_alpha * 119.853

    assert result["meter_id"] == 1
    assert result["forecast_month"] == date(2026, 11, 1)
    assert result["ml_predicted_consumption_kwh"] == 140.815
    assert result["live_projected_consumption_kwh"] == 119.853
    assert result["elapsed_days"] == 23
    assert result["total_days"] == 30
    assert result["live_projection_weight"] == round(expected_alpha, 4)
    assert result["adjusted_consumption_kwh"] == round(expected_adjusted, 3)

    service.predict_next_month.assert_called_once_with(1)
    service.predict_month_end_consumption.assert_called_once_with(1)


def test_predict_current_month_adjusted_consumption_month_mismatch(service):
    service.predict_next_month = Mock(
        return_value={
            "meter_id": 1,
            "forecast_month": date(2026, 11, 1),
            "predicted_consumption_kwh": 140.815,
        }
    )

    service.predict_month_end_consumption = Mock(
        return_value={
            "meter_id": 1,
            "month": date(2026, 12, 1),
            "actual_consumption_kwh": 100.0,
            "elapsed_days": 23,
            "remaining_days": 8,
            "average_daily_consumption_kwh": 4.0,
            "projected_remaining_consumption_kwh": 32.0,
            "projected_month_total_kwh": 132.0,
        }
    )

    with pytest.raises(HTTPException) as exc_info:
        service.predict_current_month_adjusted_consumption(1)

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Historical forecast month and live projection month "
        "must match to calculate an adjusted forecast."
    )


def test_predict_current_month_adjusted_consumption_leap_year(service):
    service.predict_next_month = Mock(
        return_value={
            "meter_id": 1,
            "forecast_month": date(2028, 2, 1),
            "predicted_consumption_kwh": 150.0,
        }
    )

    service.predict_month_end_consumption = Mock(
        return_value={
            "meter_id": 1,
            "month": date(2028, 2, 1),
            "actual_consumption_kwh": 80.0,
            "elapsed_days": 15,
            "remaining_days": 14,
            "average_daily_consumption_kwh": 5.333,
            "projected_remaining_consumption_kwh": 74.662,
            "projected_month_total_kwh": 154.662,
        }
    )

    result = service.predict_current_month_adjusted_consumption(1)

    expected_alpha = 0.60
    expected_adjusted = (1 - expected_alpha) * 150.0 + expected_alpha * 154.662

    assert result["total_days"] == 29
    assert result["live_projection_weight"] == round(expected_alpha, 4)
    assert result["adjusted_consumption_kwh"] == round(expected_adjusted, 3)
