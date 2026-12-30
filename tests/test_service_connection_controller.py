from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.controllers import service_connection_controller as controller
from app.schemas.service_connection_schema import (
    ServiceConnectionCreate,
    ServiceConnectionUpdate,
)


@pytest.fixture
def service():
    return Mock()


@pytest.fixture
def db():
    return Mock()


@pytest.fixture
def current_user():
    return SimpleNamespace(id=1, role="user")


@pytest.fixture
def connection_data():
    return ServiceConnectionCreate(
        consumer_number="TN123456",
        service_address="Chennai, Tamil Nadu",
        connection_type="domestic",
    )


@pytest.fixture
def connection():
    return SimpleNamespace(
        id=10,
        user_id=1,
        tariff_id=1,
        consumer_number="TN123456",
        service_address="Chennai, Tamil Nadu",
        connection_type="domestic",
        status="active",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        updated_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def test_create_service_connection_success(
    service, db, current_user, connection_data, connection
):
    with patch.object(
        controller, "get_service_connection_service", return_value=service
    ):
        service.create_connection.return_value = connection

        result = controller.create_service_connection(
            connection_data, service, db, current_user
        )

    assert result.id == connection.id
    assert result.consumer_number == connection.consumer_number
    assert result.service_address == connection.service_address

    service.create_connection.assert_called_once_with(
        user_id=1,
        consumer_number="TN123456",
        service_address="Chennai, Tamil Nadu",
        connection_type="domestic",
    )


def test_create_service_connection_integrity_error(
    service, db, current_user, connection_data
):
    service.create_connection.side_effect = IntegrityError(
        "INSERT", {}, Exception("duplicate")
    )

    with pytest.raises(HTTPException) as exc:
        controller.create_service_connection(connection_data, service, db, current_user)

    assert exc.value.status_code == status.HTTP_409_CONFLICT
    db.rollback.assert_called_once()


def test_create_service_connection_database_error(
    service, db, current_user, connection_data
):
    service.create_connection.side_effect = SQLAlchemyError("database failure")

    with pytest.raises(HTTPException) as exc:
        controller.create_service_connection(connection_data, service, db, current_user)

    assert exc.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    db.rollback.assert_called_once()


def test_get_my_service_connections_success(service, current_user, connection):
    service.get_user_connections.return_value = [connection]

    result = controller.get_my_service_connections(service, current_user)

    assert len(result) == 1
    assert result[0].id == connection.id
    assert result[0].consumer_number == connection.consumer_number

    service.get_user_connections.assert_called_once_with(1)


def test_get_service_connection_success(service, current_user, connection):
    service.get_connection.return_value = connection

    result = controller.get_service_connection(10, service, current_user)

    assert result.id == connection.id
    assert result.consumer_number == connection.consumer_number

    service.get_connection.assert_called_once_with(10, 1)


def test_get_service_connection_not_found(service, current_user):
    service.get_connection.return_value = None

    with pytest.raises(HTTPException) as exc:
        controller.get_service_connection(999, service, current_user)

    assert exc.value.status_code == status.HTTP_404_NOT_FOUND


def test_update_service_connection_success(service, current_user, connection):
    update_data = ServiceConnectionUpdate(service_address="Updated address")
    service.update_connection.return_value = connection

    result = controller.update_service_connection(
        10, update_data, service, current_user
    )

    assert result.id == connection.id
    assert result.service_address == connection.service_address

    service.update_connection.assert_called_once_with(
        connection_id=10,
        user_id=1,
        updates={"service_address": "Updated address"},
    )


def test_update_service_connection_not_found(service, current_user):
    update_data = ServiceConnectionUpdate(service_address="Updated address")
    service.update_connection.return_value = None

    with pytest.raises(HTTPException) as exc:
        controller.update_service_connection(999, update_data, service, current_user)

    assert exc.value.status_code == status.HTTP_404_NOT_FOUND


def test_update_service_connection_empty_payload(service, current_user):
    update_data = ServiceConnectionUpdate()

    with pytest.raises(HTTPException) as exc:
        controller.update_service_connection(10, update_data, service, current_user)

    assert exc.value.status_code == status.HTTP_400_BAD_REQUEST
    service.update_connection.assert_not_called()


def test_update_service_connection_rejects_null_field(service, current_user):
    update_data = ServiceConnectionUpdate.model_construct(service_address=None)

    with pytest.raises(HTTPException) as exc:
        controller.update_service_connection(10, update_data, service, current_user)

    assert exc.value.status_code == 422
    service.update_connection.assert_not_called()
