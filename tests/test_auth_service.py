"""Юнит-тесты бизнес-логики аутентификации (FR-01, FR-02, FR-06)."""
import pytest

from app.db.memory import InMemoryStore
from app.services import auth_service


@pytest.fixture()
def store():
    return InMemoryStore()


def test_register_user_stores_bcrypt_hash(store):
    user = auth_service.register_user(store, "a@test.com", "password123")

    assert store.get_user_by_email("a@test.com") == user
    assert user["email"] == "a@test.com"
    assert user["password"] != "password123"
    assert user["password"].startswith("$2b$")


def test_register_duplicate_email_raises(store):
    auth_service.register_user(store, "a@test.com", "password123")

    with pytest.raises(auth_service.EmailAlreadyExistsError):
        auth_service.register_user(store, "a@test.com", "other_password")


def test_authenticate_with_valid_credentials(store):
    auth_service.register_user(store, "a@test.com", "password123")

    user = auth_service.authenticate_user(store, "a@test.com", "password123")

    assert user["email"] == "a@test.com"


def test_authenticate_with_wrong_password_raises(store):
    auth_service.register_user(store, "a@test.com", "password123")

    with pytest.raises(auth_service.InvalidCredentialsError):
        auth_service.authenticate_user(store, "a@test.com", "wrong_password")


def test_authenticate_with_unknown_email_raises(store):
    with pytest.raises(auth_service.InvalidCredentialsError):
        auth_service.authenticate_user(store, "ghost@test.com", "password123")


def test_revoke_and_check_token(store):
    auth_service.revoke_token(store, "jti-1")
    auth_service.revoke_token(store, "jti-2")

    assert auth_service.is_token_revoked(store, "jti-1") is True
    assert auth_service.is_token_revoked(store, "unknown-jti") is False
