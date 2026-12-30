from unittest.mock import Mock

from app.models.service_connection import ServiceConnection
from app.services.service_connection_service import ServiceConnectionService


def test_create_connection_trims_service_address():
    repository = Mock()
    expected_connection = Mock(spec=ServiceConnection)
    repository.create.return_value = expected_connection
    service = ServiceConnectionService(repository)

    result = service.create_connection(
        user_id=1,
        consumer_number="TN123456",
        service_address="  Chennai, Tamil Nadu  ",
        connection_type="domestic",
    )

    assert result is expected_connection
    repository.create.assert_called_once_with(
        user_id=1,
        consumer_number="TN123456",
        service_address="Chennai, Tamil Nadu",
        connection_type="domestic",
    )


def test_get_connection_returns_connection_for_owner():
    repository = Mock()
    connection = Mock(spec=ServiceConnection)
    connection.user_id = 1
    repository.get_by_id.return_value = connection
    service = ServiceConnectionService(repository)

    result = service.get_connection(connection_id=10, user_id=1)

    assert result is connection
    repository.get_by_id.assert_called_once_with(10)


def test_get_connection_returns_none_for_another_user():
    repository = Mock()
    connection = Mock(spec=ServiceConnection)
    connection.user_id = 1
    repository.get_by_id.return_value = connection
    service = ServiceConnectionService(repository)

    result = service.get_connection(connection_id=10, user_id=2)

    assert result is None


def test_get_connection_returns_none_when_not_found():
    repository = Mock()
    repository.get_by_id.return_value = None
    service = ServiceConnectionService(repository)

    result = service.get_connection(connection_id=999, user_id=1)

    assert result is None


def test_get_user_connections_returns_users_connections():
    repository = Mock()
    connections = [Mock(spec=ServiceConnection), Mock(spec=ServiceConnection)]
    repository.get_by_user_id.return_value = connections
    service = ServiceConnectionService(repository)

    result = service.get_user_connections(user_id=1)

    assert result == connections
    repository.get_by_user_id.assert_called_once_with(1)


def test_update_connection_trims_address():
    repository = Mock()
    connection = Mock(spec=ServiceConnection)
    connection.user_id = 1
    repository.get_by_id.return_value = connection
    repository.update.return_value = connection
    service = ServiceConnectionService(repository)

    result = service.update_connection(
        connection_id=10,
        user_id=1,
        updates={"service_address": "  Updated address  "},
    )

    assert result is connection
    repository.update.assert_called_once_with(
        connection,
        {"service_address": "Updated address"},
    )


def test_update_connection_rejects_another_users_connection():
    repository = Mock()
    connection = Mock(spec=ServiceConnection)
    connection.user_id = 1
    repository.get_by_id.return_value = connection
    service = ServiceConnectionService(repository)

    result = service.update_connection(
        connection_id=10,
        user_id=2,
        updates={"service_address": "Updated address"},
    )

    assert result is None
    repository.update.assert_not_called()


def test_update_connection_returns_none_when_not_found():
    repository = Mock()
    repository.get_by_id.return_value = None
    service = ServiceConnectionService(repository)

    result = service.update_connection(
        connection_id=999,
        user_id=1,
        updates={"service_address": "Updated address"},
    )

    assert result is None
    repository.update.assert_not_called()


def test_update_connection_ignores_disallowed_fields():
    repository = Mock()
    connection = Mock(spec=ServiceConnection)
    connection.user_id = 1
    repository.get_by_id.return_value = connection
    service = ServiceConnectionService(repository)

    result = service.update_connection(
        connection_id=10,
        user_id=1,
        updates={"status": "inactive", "user_id": 2},
    )

    assert result is connection
    repository.update.assert_not_called()
