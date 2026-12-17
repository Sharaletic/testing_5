"""Общие фикстуры тестов: клиент API и авторизованный пользователь."""
import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_store, reset_store
from app.main import create_app

TEST_EMAIL = "user@test.com"
TEST_PASSWORD = "password123"


@pytest.fixture()
def api_store():
    """То же хранилище, которое используют обработчики запросов."""
    reset_store()
    return get_store()


@pytest.fixture()
def client(api_store):
    with TestClient(create_app()) as api_client:
        yield api_client


@pytest.fixture()
def register_and_login(client):
    def create_session(email, password=TEST_PASSWORD):
        credentials = {"email": email, "password": password}
        registration = client.post("/api/v1/auth/register", json=credentials)
        assert registration.status_code == 201, registration.text
        login = client.post("/api/v1/auth/login", json=credentials)
        assert login.status_code == 200, login.text
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    return create_session


@pytest.fixture()
def auth_headers(register_and_login):
    return register_and_login(TEST_EMAIL)
