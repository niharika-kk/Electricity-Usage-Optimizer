from datetime import datetime
from unittest.mock import Mock

import pytest

from app.dal.meter_dal import MeterDAL
from app.models.meter import Meter


@pytest.fixture
def db():
    return Mock()


@pytest.fixture
def dal(db):
    return MeterDAL(db)


@pytest.fixture
def installed_at():
    return datetime(2026, 1, 1, 10, 0, 0)


def test_create_meter(dal, db, installed_at):
    result = dal.create(
        service_connection_id=1,
        meter_number="METER-001",
        installed_at=installed_at,
    )

    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)

    assert isinstance(result, Meter)
    assert result.service_connection_id == 1
    assert result.meter_number == "METER-001"
    assert result.installed_at == installed_at


def test_get_by_id_found(dal, db):
    meter = Meter(id=1, service_connection_id=1, meter_number="METER-001")
    db.query.return_value.filter.return_value.first.return_value = meter

    result = dal.get_by_id(1)

    assert result is meter
    db.query.assert_called_once_with(Meter)


def test_get_by_id_not_found(dal, db):
    db.query.return_value.filter.return_value.first.return_value = None

    result = dal.get_by_id(999)

    assert result is None


def test_get_by_service_connection_id_found(dal, db):
    meter = Meter(id=1, service_connection_id=1, meter_number="METER-001")
    db.query.return_value.filter.return_value.first.return_value = meter

    result = dal.get_by_service_connection_id(1)

    assert result is meter
    db.query.assert_called_once_with(Meter)


def test_get_by_service_connection_id_not_found(dal, db):
    db.query.return_value.filter.return_value.first.return_value = None

    result = dal.get_by_service_connection_id(999)

    assert result is None
