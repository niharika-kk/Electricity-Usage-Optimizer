from unittest.mock import Mock

import pytest

from app.dal.tariff_dal import TariffDAL
from app.models.tariff import Tariff
from app.schemas.tariff_schema import TariffCreate, TariffUpdate


@pytest.fixture
def db():
    return Mock()


@pytest.fixture
def tariff_dal(db):
    return TariffDAL(db)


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


@pytest.fixture
def tariff():
    return Tariff(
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
    )


def test_create_tariff_success(tariff_dal, db, tariff_data):
    result = tariff_dal.create(tariff_data)

    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once()

    assert isinstance(result, Tariff)
    assert result.name == "Domestic"
    assert result.rate_per_kwh == 5.0


def test_create_tariff_database_error(tariff_dal, db, tariff_data):
    db.commit.side_effect = RuntimeError("Database failure")

    with pytest.raises(RuntimeError, match="Database failure"):
        tariff_dal.create(tariff_data)

    db.rollback.assert_called_once()


def test_get_all_tariffs(tariff_dal, db, tariff):
    db.scalars.return_value.all.return_value = [tariff]

    result = tariff_dal.get_all()

    assert result == [tariff]
    db.scalars.assert_called_once()


def test_get_all_tariffs_empty(tariff_dal, db):
    db.scalars.return_value.all.return_value = []

    result = tariff_dal.get_all()

    assert result == []


def test_get_tariff_by_id(tariff_dal, db, tariff):
    db.scalar.return_value = tariff

    result = tariff_dal.get_by_id(1)

    assert result is tariff
    db.scalar.assert_called_once()


def test_get_tariff_by_id_not_found(tariff_dal, db):
    db.scalar.return_value = None

    result = tariff_dal.get_by_id(999)

    assert result is None


def test_update_tariff_success(tariff_dal, db, tariff):
    update_data = TariffUpdate(name="Updated Domestic")

    result = tariff_dal.update(tariff, update_data)

    assert result is tariff
    assert tariff.name == "Updated Domestic"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(tariff)


def test_update_tariff_database_error(tariff_dal, db, tariff):
    update_data = TariffUpdate(name="Updated Domestic")
    db.commit.side_effect = RuntimeError("Database failure")

    with pytest.raises(RuntimeError, match="Database failure"):
        tariff_dal.update(tariff, update_data)

    db.rollback.assert_called_once()


def test_delete_tariff_success(tariff_dal, db, tariff):
    tariff_dal.delete(tariff)

    assert tariff.is_deleted is True
    assert tariff.is_active is False
    assert tariff.deleted_at is not None

    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(tariff)


def test_delete_tariff_database_error(tariff_dal, db, tariff):
    db.commit.side_effect = RuntimeError("Database failure")

    with pytest.raises(RuntimeError, match="Database failure"):
        tariff_dal.delete(tariff)

    db.rollback.assert_called_once()


def test_deactivate_deleted_tariffs(tariff_dal, db):
    deleted_tariff = Tariff(
        id=2,
        name="Old Domestic",
        rate_per_kwh=5.0,
        tariff_type="domestic",
        slab1_limit=100,
        slab1_rate=0.0,
        slab2_limit=200,
        slab2_rate=2.5,
        slab3_rate=5.0,
        is_active=True,
        is_deleted=True,
    )
    db.scalars.return_value.all.return_value = [deleted_tariff]

    result = tariff_dal.deactivate_deleted_tariffs()

    assert result == 1
    assert deleted_tariff.is_active is False
    db.commit.assert_called_once()


def test_deactivate_deleted_tariffs_none_found(tariff_dal, db):
    db.scalars.return_value.all.return_value = []

    result = tariff_dal.deactivate_deleted_tariffs()

    assert result == 0
    db.commit.assert_called_once()


def test_deactivate_deleted_tariffs_database_error(tariff_dal, db):
    db.scalars.side_effect = RuntimeError("Database failure")

    with pytest.raises(RuntimeError, match="Database failure"):
        tariff_dal.deactivate_deleted_tariffs()

    db.rollback.assert_called_once()
