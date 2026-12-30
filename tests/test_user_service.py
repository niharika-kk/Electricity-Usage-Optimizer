from unittest.mock import Mock, patch

from app.models.user import User
from app.schemas.user_schema import UserCreate, UserLogin
from app.services.user_service import UserService


def test_create_user_hashes_password():
    # Arrange: prepare a fake repository and service
    repository = Mock()
    expected_user = Mock(spec=User)
    repository.create_user.return_value = expected_user

    service = UserService(repository)
    user_data = UserCreate(
        full_name="Test User",
        email="test@example.com",
        password="StrongPass123!",
    )

    # Act: create the user
    result = service.create_user(user_data)

    # Assert: verify the repository receives a hashed password
    repository.create_user.assert_called_once()
    args = repository.create_user.call_args.args

    assert args[0] == user_data
    assert args[1] != user_data.password
    assert result is expected_user


def test_login_user_with_unknown_email_returns_none():
    repository = Mock()
    repository.get_user_by_email.return_value = None

    service = UserService(repository)
    login_data = UserLogin(
        email="unknown@example.com",
        password="StrongPass123!",
    )

    result = service.login_user(login_data)

    assert result is None


def test_login_user_with_correct_password_returns_user():
    repository = Mock()
    user = Mock()
    user.is_active = True
    user.is_deleted = False
    user.hashed_password = "stored-password-hash"

    repository.get_user_by_email.return_value = user

    service = UserService(repository)
    login_data = UserLogin(
        email="test@example.com",
        password="TestPassword123!",
    )

    with patch(
        "app.services.user_service.verify_password",
        return_value=True,
    ) as mock_verify:
        result = service.login_user(login_data)

    assert result is user
    mock_verify.assert_called_once_with(
        "TestPassword123!",
        "stored-password-hash",
    )


def test_login_user_with_incorrect_password_returns_none():
    repository = Mock()
    user = Mock()
    user.is_active = True
    user.is_deleted = False
    user.hashed_password = "stored-password-hash"

    repository.get_user_by_email.return_value = user

    service = UserService(repository)
    login_data = UserLogin(
        email="test@example.com",
        password="WrongPassword123!",
    )

    with patch(
        "app.services.user_service.verify_password",
        return_value=False,
    ):
        result = service.login_user(login_data)

    assert result is None


def test_login_user_with_inactive_account_returns_none():
    repository = Mock()
    user = Mock()
    user.is_active = False
    user.is_deleted = False
    user.hashed_password = "stored-password-hash"

    repository.get_user_by_email.return_value = user

    service = UserService(repository)
    login_data = UserLogin(
        email="test@example.com",
        password="TestPassword123!",
    )

    result = service.login_user(login_data)

    assert result is None


def test_login_user_with_deleted_account_returns_none():
    repository = Mock()
    user = Mock()
    user.is_active = True
    user.is_deleted = True
    user.hashed_password = "stored-password-hash"

    repository.get_user_by_email.return_value = user

    service = UserService(repository)
    login_data = UserLogin(
        email="test@example.com",
        password="TestPassword123!",
    )

    result = service.login_user(login_data)

    assert result is None


def test_login_user_without_password_hash_returns_none():
    repository = Mock()
    user = Mock()
    user.is_active = True
    user.is_deleted = False
    user.hashed_password = None

    repository.get_user_by_email.return_value = user

    service = UserService(repository)
    login_data = UserLogin(
        email="test@example.com",
        password="TestPassword123!",
    )

    result = service.login_user(login_data)

    assert result is None


def test_get_user_by_id_returns_user():
    repository = Mock()
    user = Mock()
    repository.get_user_by_id.return_value = user
    service = UserService(repository)

    result = service.get_user_by_id(1)

    assert result is user
    repository.get_user_by_id.assert_called_once_with(1)


def test_get_all_users_returns_users():
    repository = Mock()
    users = [Mock(), Mock()]
    repository.get_all_users.return_value = users
    service = UserService(repository)

    result = service.get_all_users()

    assert result == users
    repository.get_all_users.assert_called_once_with()


def test_update_user_returns_none_when_user_not_found():
    repository = Mock()
    repository.get_user_by_id.return_value = None
    service = UserService(repository)
    user_data = Mock()

    result = service.update_user(999, user_data)

    assert result is None
    repository.update_user.assert_not_called()


def test_update_user_updates_existing_user():
    repository = Mock()
    user = Mock()
    user_data = Mock()
    repository.get_user_by_id.return_value = user
    repository.update_user.return_value = user
    service = UserService(repository)

    result = service.update_user(1, user_data)

    assert result is user
    repository.update_user.assert_called_once_with(user, user_data)


def test_delete_user_returns_false_when_user_not_found():
    repository = Mock()
    repository.get_user_by_id.return_value = None
    service = UserService(repository)

    result = service.delete_user(999)

    assert result is False
    repository.delete_user.assert_not_called()


def test_delete_user_deletes_existing_user():
    repository = Mock()
    user = Mock()
    repository.get_user_by_id.return_value = user
    service = UserService(repository)

    result = service.delete_user(1)

    assert result is True
    repository.delete_user.assert_called_once_with(user)
