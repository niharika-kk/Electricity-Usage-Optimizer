from unittest.mock import patch

from fastapi.testclient import TestClient

from app import database

# Prevent database table creation during import.
with patch.object(database.Base.metadata, "create_all") as mock_create_all:
    from app.main import app

    mock_create_all.assert_called_once_with(bind=database.engine)


client = TestClient(app)


def test_application_metadata():
    assert app.title == "Electricity Usage Optimizer"
    assert app.version == "1.0.0"


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to Electricity Usage Optimizer!"}


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
