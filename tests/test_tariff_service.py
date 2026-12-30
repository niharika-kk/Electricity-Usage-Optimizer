from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from app.schemas.tariff_schema import TariffCreate, TariffResponse, TariffUpdate
from app.services.tariff_service import TariffService


@pytest.fixture
def repository():
    return Mock()


@pytest.fixture
def service(repository):
    return TariffService(repository)


@pytest.fixture
def tariff():
    return TariffResponse(
        id=1,
        name="Domestic",
        rate_per_kwh=5.0,
        tariff_type="domestic",
        slab1_limit=100,
        slab1_rate=0.0,
        slab2_limit=200,
        slab2_rate=2.5,
        slab3_rate=5.0,
        is_active=True,
        is_deleted=False,
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
        deleted_at=None,
    )


@pytest.fixture
def tariff_data():
    return TariffCreate(
        name="Domestic",
        rate_per_kwh=5.0,
        tariff_type="domestic",
        slab1_limit=100,
        slab1_rate=0.0,
        slab2_limit=200,
        slab2_rate=2.5,
        slab3_rate=5.0,
    )


def test_create_tariff(service, repository, tariff, tariff_data):
    repository.create.return_value = tariff

    result = service.create_tariff(tariff_data)

    assert result.id == tariff.id
    assert result.name == tariff.name
    repository.create.assert_called_once_with(tariff_data)


def test_get_all_tariffs(service, repository, tariff):
    repository.get_all.return_value = [tariff]

    result = service.get_all_tariffs()

    assert len(result) == 1
    assert result[0].id == tariff.id
    repository.get_all.assert_called_once_with()


def test_get_all_tariffs_empty(service, repository):
    repository.get_all.return_value = []

    result = service.get_all_tariffs()

    assert result == []


def test_get_tariff_by_id(service, repository, tariff):
    repository.get_by_id.return_value = tariff

    result = service.get_tariff_by_id(1)

    assert result.id == tariff.id
    repository.get_by_id.assert_called_once_with(1)


def test_get_tariff_by_id_not_found(service, repository):
    repository.get_by_id.return_value = None

    with pytest.raises(HTTPException) as exc:
        service.get_tariff_by_id(999)

    assert exc.value.status_code == 404
    assert exc.value.detail == "Tariff not found"


def test_update_tariff(service, repository, tariff):
    update_data = TariffUpdate(name="Updated Domestic")
    repository.get_by_id.return_value = tariff
    repository.update.return_value = tariff

    result = service.update_tariff(1, update_data)

    assert result.id == tariff.id
    repository.get_by_id.assert_called_once_with(1)
    repository.update.assert_called_once_with(tariff, update_data)


def test_update_tariff_not_found(service, repository):
    repository.get_by_id.return_value = None
    update_data = TariffUpdate(name="Updated Domestic")

    with pytest.raises(HTTPException) as exc:
        service.update_tariff(999, update_data)

    assert exc.value.status_code == 404
    repository.update.assert_not_called()


def test_delete_tariff(service, repository, tariff):
    repository.get_by_id.return_value = tariff

    result = service.delete_tariff(1)

    assert result is None
    repository.get_by_id.assert_called_once_with(1)
    repository.delete.assert_called_once_with(tariff)


def test_delete_tariff_not_found(service, repository):
    repository.get_by_id.return_value = None

    with pytest.raises(HTTPException) as exc:
        service.delete_tariff(999)

    assert exc.value.status_code == 404
    repository.delete.assert_not_called()


def test_deactivate_deleted_tariffs(service, repository):
    repository.deactivate_deleted_tariffs.return_value = 3

    result = service.deactivate_deleted_tariffs()

    assert result == 3
    repository.deactivate_deleted_tariffs.assert_called_once_with()
