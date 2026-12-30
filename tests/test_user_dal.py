from unittest.mock import Mock

import pytest

from app.dal.user_dal import UserDAL
from app.models.user import User
from app.schemas.user_schema import UserCreate, UserUpdate


@pytest.fixture
def db():
    return Mock()


@pytest.fixture
def dal(db):
    return UserDAL(db)


@pytest.fixture
def user_data():
    return UserCreate(
        full_name="Test User",
        email="test@example.com",
        password="StrongPass123!",
        address="Test Address",
        household_size=3,
    )


def test_create_user_success(dal, db, user_data):
    def assign_id(user):
        user.id = 1

    db.flush.side_effect = lambda: assign_id(db.add.call_args.args[0])

    result = dal.create_user(user_data, "hashed_password")

    assert result.id == 1
    assert result.consumer_number == "CONSUMER-000001"
    assert result.hashed_password == "hashed_password"
    assert result.role == "user"
    assert result.is_active is True
    assert result.is_deleted is False
    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


def test_create_user_rolls_back_on_error(dal, db, user_data):
    def assign_id(user):
        user.id = 1

    db.flush.side_effect = lambda: assign_id(db.add.call_args.args[0])
    db.commit.side_effect = RuntimeError("Database error")

    with pytest.raises(RuntimeError, match="Database error"):
        dal.create_user(user_data, "hashed_password")

    db.rollback.assert_called_once()


def test_get_user_by_email(dal, db):
    expected_user = Mock(spec=User)
    db.scalar.return_value = expected_user

    result = dal.get_user_by_email("test@example.com")

    assert result is expected_user
    db.scalar.assert_called_once()


def test_get_user_by_id(dal, db):
    expected_user = Mock(spec=User)
    db.scalar.return_value = expected_user

    result = dal.get_user_by_id(1)

    assert result is expected_user
    db.scalar.assert_called_once()


def test_get_all_users(dal, db):
    expected_users = [Mock(spec=User), Mock(spec=User)]
    db.scalars.return_value.all.return_value = expected_users

    result = dal.get_all_users()

    assert result == expected_users
    db.scalars.assert_called_once()


def test_update_user_success(dal, db):
    user = Mock(spec=User)
    update_data = UserUpdate(full_name="Updated User")
    user_data = update_data

    result = dal.update_user(user, user_data)

    assert result is user
    assert user.full_name == "Updated User"
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(user)


def test_update_user_rolls_back_on_error(dal, db):
    user = Mock(spec=User)
    update_data = UserUpdate(full_name="Updated User")
    db.commit.side_effect = RuntimeError("Database error")

    with pytest.raises(RuntimeError, match="Database error"):
        dal.update_user(user, update_data)

    db.rollback.assert_called_once()


def test_delete_user_success(dal, db):
    user = Mock(spec=User)
    user.is_deleted = False
    user.deleted_at = None

    result = dal.delete_user(user)

    assert result is None
    assert user.is_deleted is True
    assert user.deleted_at is not None
    db.commit.assert_called_once()


def test_delete_user_rolls_back_on_error(dal, db):
    user = Mock(spec=User)
    db.commit.side_effect = RuntimeError("Database error")

    with pytest.raises(RuntimeError, match="Database error"):
        dal.delete_user(user)

    db.rollback.assert_called_once()
