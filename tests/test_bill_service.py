from datetime import date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from app.schemas.bill_schema import BillResponse
from app.services.bill_service import BillService


@pytest.fixture
def bill_repository():
    return Mock()


@pytest.fixture
def connection_repository():
    return Mock()


@pytest.fixture
def tariff_repository():
    return Mock()


@pytest.fixture
def meter_repository():
    return Mock()


@pytest.fixture
def reading_repository():
    return Mock()


@pytest.fixture
def service(
    bill_repository,
    connection_repository,
    tariff_repository,
    meter_repository,
    reading_repository,
):
    return BillService(
        bill_repository,
        connection_repository,
        tariff_repository,
        meter_repository,
        reading_repository,
    )


@pytest.fixture
def connection():
    return SimpleNamespace(
        id=1,
        tariff_id=1,
        status="active",
    )


@pytest.fixture
def tariff():
    return SimpleNamespace(
        id=1,
        slab1_limit=100,
        slab1_rate=Decimal("2.00"),
        slab2_limit=200,
        slab2_rate=Decimal("3.00"),
        slab3_rate=Decimal("5.00"),
        is_active=True,
    )


@pytest.fixture
def meter():
    return SimpleNamespace(id=1)


@pytest.fixture
def january_readings():
    start = datetime(2025, 1, 1)

    return [
        SimpleNamespace(
            reading_timestamp=start + timedelta(minutes=15 * index),
            energy_kwh=Decimal("0.100"),
        )
        for index in range(31 * 96)
    ]


@pytest.fixture
def bill():
    return SimpleNamespace(
        id=1,
        service_connection_id=1,
        billing_month=date(2025, 1, 1),
        total_consumption_kwh=Decimal("297.600"),
        total_amount=Decimal("988.00"),
        created_at=datetime(2025, 2, 1),
    )


def test_calculate_bill_amount_slab_one(service, tariff):
    result = service._calculate_bill_amount(
        Decimal("50"),
        tariff,
    )

    assert result == Decimal("100.00")


def test_calculate_bill_amount_slab_two(service, tariff):
    result = service._calculate_bill_amount(
        Decimal("150"),
        tariff,
    )

    assert result == Decimal("350.00")


def test_calculate_bill_amount_slab_three(service, tariff):
    result = service._calculate_bill_amount(
        Decimal("250"),
        tariff,
    )

    assert result == Decimal("750.00")


def test_calculate_monthly_consumption_success(
    service,
    meter_repository,
    reading_repository,
    meter,
    january_readings,
):
    meter_repository.get_all_by_service_connection_id.return_value = [meter]
    reading_repository.get_by_meter_and_date_range.return_value = january_readings

    result = service._calculate_monthly_consumption(
        1,
        date(2025, 1, 1),
    )

    assert result == Decimal("297.600")
    reading_repository.get_by_meter_and_date_range.assert_called_once()


def test_calculate_monthly_consumption_no_meters(
    service,
    meter_repository,
):
    meter_repository.get_all_by_service_connection_id.return_value = []

    with pytest.raises(HTTPException) as exc:
        service._calculate_monthly_consumption(
            1,
            date(2025, 1, 1),
        )

    assert exc.value.status_code == 404


def test_calculate_monthly_consumption_incomplete_readings(
    service,
    meter_repository,
    reading_repository,
    meter,
):
    meter_repository.get_all_by_service_connection_id.return_value = [meter]
    reading_repository.get_by_meter_and_date_range.return_value = [
        SimpleNamespace(
            reading_timestamp=datetime(2025, 1, 1),
            energy_kwh=Decimal("0.100"),
        )
    ]

    with pytest.raises(HTTPException) as exc:
        service._calculate_monthly_consumption(
            1,
            date(2025, 1, 1),
        )

    assert exc.value.status_code == 400
    assert "Incomplete readings" in exc.value.detail


def test_calculate_monthly_consumption_invalid_interval(
    service,
    meter_repository,
    reading_repository,
    meter,
    january_readings,
):
    meter_repository.get_all_by_service_connection_id.return_value = [meter]

    january_readings[1].reading_timestamp = january_readings[0].reading_timestamp

    reading_repository.get_by_meter_and_date_range.return_value = january_readings

    with pytest.raises(HTTPException) as exc:
        service._calculate_monthly_consumption(
            1,
            date(2025, 1, 1),
        )

    assert exc.value.status_code == 400
    assert "Missing or duplicate" in exc.value.detail


def test_generate_bill_success(
    service,
    bill_repository,
    connection_repository,
    tariff_repository,
    meter_repository,
    reading_repository,
    connection,
    tariff,
    meter,
    january_readings,
    bill,
):
    bill_repository.get_by_connection_and_month.return_value = None
    connection_repository.get_by_id.return_value = connection
    tariff_repository.get_by_id.return_value = tariff
    meter_repository.get_all_by_service_connection_id.return_value = [meter]
    reading_repository.get_by_meter_and_date_range.return_value = january_readings
    bill_repository.create.return_value = bill

    result = service.generate_bill(
        1,
        date(2025, 1, 1),
    )

    assert isinstance(result, BillResponse)
    assert result.id == 1
    assert result.total_consumption_kwh == Decimal("297.600")
    assert result.total_amount == Decimal("988.00")

    bill_repository.create.assert_called_once_with(
        service_connection_id=1,
        billing_month=date(2025, 1, 1),
        total_consumption_kwh=Decimal("297.600"),
        total_amount=Decimal("988.00"),
    )


def test_generate_bill_invalid_billing_month(service):
    with pytest.raises(HTTPException) as exc:
        service.generate_bill(
            1,
            date(2025, 1, 15),
        )

    assert exc.value.status_code == 400


def test_generate_bill_already_exists(
    service,
    bill_repository,
    bill,
):
    bill_repository.get_by_connection_and_month.return_value = bill

    with pytest.raises(HTTPException) as exc:
        service.generate_bill(
            1,
            date(2025, 1, 1),
        )

    assert exc.value.status_code == 409


def test_generate_bill_connection_not_found(
    service,
    bill_repository,
    connection_repository,
):
    bill_repository.get_by_connection_and_month.return_value = None
    connection_repository.get_by_id.return_value = None

    with pytest.raises(HTTPException) as exc:
        service.generate_bill(
            1,
            date(2025, 1, 1),
        )

    assert exc.value.status_code == 404


def test_generate_bill_inactive_connection(
    service,
    bill_repository,
    connection_repository,
):
    bill_repository.get_by_connection_and_month.return_value = None
    connection_repository.get_by_id.return_value = SimpleNamespace(
        id=1,
        tariff_id=1,
        status="inactive",
    )

    with pytest.raises(HTTPException) as exc:
        service.generate_bill(
            1,
            date(2025, 1, 1),
        )

    assert exc.value.status_code == 400


def test_generate_bill_tariff_not_found(
    service,
    bill_repository,
    connection_repository,
    tariff_repository,
    connection,
):
    bill_repository.get_by_connection_and_month.return_value = None
    connection_repository.get_by_id.return_value = connection
    tariff_repository.get_by_id.return_value = None

    with pytest.raises(HTTPException) as exc:
        service.generate_bill(
            1,
            date(2025, 1, 1),
        )

    assert exc.value.status_code == 404


def test_generate_bill_inactive_tariff(
    service,
    bill_repository,
    connection_repository,
    tariff_repository,
    connection,
    tariff,
):
    tariff.is_active = False
    bill_repository.get_by_connection_and_month.return_value = None
    connection_repository.get_by_id.return_value = connection
    tariff_repository.get_by_id.return_value = tariff

    with pytest.raises(HTTPException) as exc:
        service.generate_bill(
            1,
            date(2025, 1, 1),
        )

    assert exc.value.status_code == 400


def test_get_bill_success(
    service,
    bill_repository,
    bill,
):
    bill_repository.get_by_id.return_value = bill

    result = service.get_bill(1)

    assert isinstance(result, BillResponse)
    assert result.id == 1
    bill_repository.get_by_id.assert_called_once_with(1)


def test_get_bill_not_found(
    service,
    bill_repository,
):
    bill_repository.get_by_id.return_value = None

    with pytest.raises(HTTPException) as exc:
        service.get_bill(999)

    assert exc.value.status_code == 404
    assert exc.value.detail == "Bill not found."
