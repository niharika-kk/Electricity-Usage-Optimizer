from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException, Response, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.controllers import user_controller as controller
from app.schemas.user_schema import UserCreate, UserUpdate


@pytest.fixture
def repository():
    return Mock()


@pytest.fixture
def db():
    return Mock()


@pytest.fixture
def user():
    return SimpleNamespace(
        id=1,
        full_name="Test User",
        email="test@example.com",
        address="Test Address",
        household_size=3,
        is_active=True,
        is_verified=True,
        is_deleted=False,
        deleted_at=None,
        role="user",
        consumer_number="CONSUMER-000001",
        created_at=None,
        updated_at=None,
    )


@pytest.fixture
def user_data():
    return UserCreate(
        full_name="Test User",
        email="test@example.com",
        password="StrongPass123!",
        address="Test Address",
        household_size=3,
    )


def test_create_user_success(repository, db, user_data, user):
    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.create_user.return_value = user

        result = controller.create_user(user_data, db, repository)

    assert result is user


def test_create_user_integrity_error_rolls_back(repository, db, user_data):
    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.create_user.side_effect = IntegrityError(
            "INSERT", {}, Exception("duplicate")
        )

        with pytest.raises(HTTPException) as exc:
            controller.create_user(user_data, db, repository)

    assert exc.value.status_code == 409
    db.rollback.assert_called_once()


def test_create_user_database_error_rolls_back(repository, db, user_data):
    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.create_user.side_effect = SQLAlchemyError(
            "database failure"
        )

        with pytest.raises(HTTPException) as exc:
            controller.create_user(user_data, db, repository)

    assert exc.value.status_code == 500
    db.rollback.assert_called_once()


def test_login_user_success(repository, user):
    form = SimpleNamespace(
        username="test@example.com",
        password="StrongPass123!",
    )

    with (
        patch.object(controller, "UserService") as service_class,
        patch.object(controller, "create_access_token", return_value="test-token"),
    ):
        service_class.return_value.login_user.return_value = user

        result = controller.login_user(form, repository)

    assert result.access_token == "test-token"
    assert result.token_type == "bearer"


def test_login_user_invalid_email_returns_401(repository):
    form = SimpleNamespace(
        username="not-an-email",
        password="StrongPass123!",
    )

    with pytest.raises(HTTPException) as exc:
        controller.login_user(form, repository)

    assert exc.value.status_code == 401


def test_login_user_invalid_credentials_returns_401(repository):
    form = SimpleNamespace(
        username="test@example.com",
        password="WrongPassword123!",
    )

    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.login_user.return_value = None

        with pytest.raises(HTTPException) as exc:
            controller.login_user(form, repository)

    assert exc.value.status_code == 401


def test_get_all_users_returns_users(repository, user):
    users = [user]

    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.get_all_users.return_value = users

        result = controller.get_all_users(repository, current_user=user)

    assert result == users


def test_get_my_profile_returns_current_user(user):
    assert controller.get_my_profile(current_user=user) is user


def test_get_user_forbidden_for_another_user(repository, user):
    other_user = SimpleNamespace(id=2, role="user")

    with pytest.raises(HTTPException) as exc:
        controller.get_user(1, repository, other_user)

    assert exc.value.status_code == 403


def test_get_user_not_found(repository, user):
    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.get_user_by_id.return_value = None

        with pytest.raises(HTTPException) as exc:
            controller.get_user(1, repository, user)

    assert exc.value.status_code == 404


def test_get_user_success(repository, user):
    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.get_user_by_id.return_value = user

        result = controller.get_user(1, repository, user)

    assert result is user


def test_update_user_success(repository, db, user):
    data = UserUpdate(full_name="Updated User")

    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.update_user.return_value = user

        result = controller.update_user(1, data, db, repository, user)

    assert result is user


def test_update_user_not_found(repository, db, user):
    data = UserUpdate(full_name="Updated User")

    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.update_user.return_value = None

        with pytest.raises(HTTPException) as exc:
            controller.update_user(1, data, db, repository, user)

    assert exc.value.status_code == 404


def test_update_user_integrity_error(repository, db, user):
    data = UserUpdate(email="new@example.com")

    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.update_user.side_effect = IntegrityError(
            "UPDATE", {}, Exception("duplicate")
        )

        with pytest.raises(HTTPException) as exc:
            controller.update_user(1, data, db, repository, user)

    assert exc.value.status_code == 409
    db.rollback.assert_called_once()


def test_update_user_database_error(repository, db, user):
    data = UserUpdate(full_name="Updated User")

    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.update_user.side_effect = SQLAlchemyError(
            "database failure"
        )

        with pytest.raises(HTTPException) as exc:
            controller.update_user(1, data, db, repository, user)

    assert exc.value.status_code == 500
    db.rollback.assert_called_once()


def test_delete_user_success(repository, db, user):
    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.delete_user.return_value = True

        result = controller.delete_user(1, db, repository, user)

    assert isinstance(result, Response)
    assert result.status_code == status.HTTP_204_NO_CONTENT


def test_delete_user_not_found(repository, db, user):
    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.delete_user.return_value = False

        with pytest.raises(HTTPException) as exc:
            controller.delete_user(1, db, repository, user)

    assert exc.value.status_code == 404


def test_delete_user_database_error(repository, db, user):
    with patch.object(controller, "UserService") as service_class:
        service_class.return_value.delete_user.side_effect = SQLAlchemyError(
            "database failure"
        )

        with pytest.raises(HTTPException) as exc:
            controller.delete_user(1, db, repository, user)

    assert exc.value.status_code == 500
    db.rollback.assert_called_once()


def test_update_user_forbidden_for_another_user(repository, db):
    current_user = SimpleNamespace(id=2, role="user")
    data = UserUpdate(full_name="Updated User")

    with pytest.raises(HTTPException) as exc:
        controller.update_user(1, data, db, repository, current_user)

    assert exc.value.status_code == 403


def test_delete_user_forbidden_for_another_user(repository, db):
    current_user = SimpleNamespace(id=2, role="user")

    with pytest.raises(HTTPException) as exc:
        controller.delete_user(1, db, repository, current_user)

    assert exc.value.status_code == 403
