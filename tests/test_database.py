from unittest.mock import Mock, patch

import pytest

from app import database


def test_get_db_closes_session():
    mock_session = Mock()

    with patch.object(database, "SessionLocal", return_value=mock_session):
        generator = database.get_db()
        result = next(generator)

        assert result is mock_session

        with pytest.raises(StopIteration):
            next(generator)

    mock_session.close.assert_called_once()


def test_update_user_table_executes_all_statements():
    mock_connection = Mock()
    mock_context = Mock()
    mock_context.__enter__ = Mock(return_value=mock_connection)
    mock_context.__exit__ = Mock(return_value=False)

    with patch.object(database, "engine") as mock_engine:
        mock_engine.begin.return_value = mock_context

        database.update_user_table()

    assert mock_connection.execute.call_count == 8


def test_update_user_table_propagates_database_error():
    with patch.object(database, "engine") as mock_engine:
        mock_engine.begin.side_effect = RuntimeError("Database unavailable")

        with pytest.raises(RuntimeError, match="Database unavailable"):
            database.update_user_table()
