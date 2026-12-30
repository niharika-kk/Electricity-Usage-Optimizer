from datetime import datetime
from unittest.mock import Mock

import pytest

from app.models.meter import Meter
from app.services.meter_service import MeterService


@pytest.fixture
def repository():
    return Mock()


@pytest.fixture
def service(repository):
    return MeterService(repository)


@pytest.fixture
def installed_at():
    return datetime(2026, 1, 1, 10, 0, 0)


@pytest.fixture
def meter(installed_at):
    return Meter(
        id=1,
        service_connection_id=1,
        meter_number="METER-001",
        installed_at=installed_at,
    )


def test_create_meter_success(service, repository, installed_at, meter):
    repository.get_by_service_connection_id.return_value = None
    repository.create.return_value = meter

    result = service.create_meter(
        service_connection_id=1,
        meter_number="METER-001",
        installed_at=installed_at,
    )

    assert result is meter
    repository.create.assert_called_once_with(
        service_connection_id=1,
        meter_number="METER-001",
        installed_at=installed_at,
    )


def test_create_meter_duplicate_connection(service, repository, installed_at, meter):
    repository.get_by_service_connection_id.return_value = meter

    with pytest.raises(
        ValueError,
        match="A meter already exists for this service connection.",
    ):
        service.create_meter(
            service_connection_id=1,
            meter_number="METER-002",
            installed_at=installed_at,
        )

    repository.create.assert_not_called()


def test_get_meter_found(service, repository, meter):
    repository.get_by_id.return_value = meter

    result = service.get_meter(1)

    assert result is meter
    repository.get_by_id.assert_called_once_with(1)


def test_get_meter_not_found(service, repository):
    repository.get_by_id.return_value = None

    result = service.get_meter(999)

    assert result is None
