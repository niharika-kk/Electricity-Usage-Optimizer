from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, patch

import jwt
import pytest
from fastapi import HTTPException

from app.security import (
    create_access_token,
    decode_access_token,
    get_current_admin,
    get_current_user,
)


def test_create_access_token_contains_user_id():
    token = create_access_token(1)

    payload = decode_access_token(token)

    assert payload["sub"] == "1"
    assert "exp" in payload


def test_decode_access_token_rejects_invalid_token():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("invalid.token.value")


def test_get_current_user_returns_valid_user():
    user = Mock()
    user.is_active = True
    user.is_deleted = False

    with patch("app.security.UserDAL") as mock_dal:
        mock_dal.return_value.get_user_by_id.return_value = user

        result = get_current_user(
            token=create_access_token(1),
            db=Mock(),
        )

    assert result is user
    mock_dal.return_value.get_user_by_id.assert_called_once_with(1)


def test_get_current_user_rejects_invalid_token():
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(token="invalid.token", db=Mock())

    assert exc_info.value.status_code == 401


def test_get_current_user_rejects_missing_subject():
    with (
        patch(
            "app.security.decode_access_token",
            return_value={},
        ),
        pytest.raises(HTTPException) as exc_info,
    ):
        get_current_user(token="valid-looking-token", db=Mock())

    assert exc_info.value.status_code == 401


def test_get_current_user_rejects_non_numeric_subject():
    with (
        patch(
            "app.security.decode_access_token",
            return_value={"sub": "not-a-number"},
        ),
        pytest.raises(HTTPException) as exc_info,
    ):
        get_current_user(token="valid-looking-token", db=Mock())

    assert exc_info.value.status_code == 401


@pytest.mark.parametrize(
    "user",
    [
        None,
        Mock(is_active=False, is_deleted=False),
        Mock(is_active=True, is_deleted=True),
    ],
)
def test_get_current_user_rejects_unavailable_user(user):
    with patch("app.security.UserDAL") as mock_dal:
        mock_dal.return_value.get_user_by_id.return_value = user

        with pytest.raises(HTTPException) as exc_info:
            get_current_user(
                token=create_access_token(1),
                db=Mock(),
            )

    assert exc_info.value.status_code == 401


def test_get_current_admin_allows_admin():
    admin = Mock()
    admin.role = "admin"

    result = get_current_admin(current_user=admin)

    assert result is admin


def test_get_current_admin_rejects_regular_user():
    user = Mock()
    user.role = "user"

    with pytest.raises(HTTPException) as exc_info:
        get_current_admin(current_user=user)

    assert exc_info.value.status_code == 403


def test_decode_access_token_rejects_expired_token():
    from app.config.settings import settings

    expired_payload = {
        "sub": "1",
        "exp": datetime.now(UTC) - timedelta(minutes=5),
    }
    token = jwt.encode(
        expired_payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)
