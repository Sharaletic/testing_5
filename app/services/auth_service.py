"""Бизнес-логика аутентификации (FR-01, FR-02, FR-06)."""
from app.core.security import hash_password, verify_password
from app.db.memory import InMemoryStore


class EmailAlreadyExistsError(Exception):
    """Пользователь с таким email уже зарегистрирован (FR-01 -> 400)."""


class InvalidCredentialsError(Exception):
    """Неверный email или пароль (FR-02 -> 401)."""


def register_user(store: InMemoryStore, email: str, password: str) -> dict:
    """Регистрация пользователя: email уникален, пароль сохраняется bcrypt-хешем."""
    if store.get_user_by_email(email) is not None:
        raise EmailAlreadyExistsError("Email already exists")
    user = {
        "id": store.next_user_id(),
        "email": email,
        "password": hash_password(password),
    }
    return store.add_user(user)


def authenticate_user(store: InMemoryStore, email: str, password: str) -> dict:
    """Проверка учетных данных. При успехе возвращает пользователя."""
    user = store.get_user_by_email(email)
    if user is None or not verify_password(password, user["password"]):
        raise InvalidCredentialsError("Invalid email or password")
    return user


def revoke_token(store: InMemoryStore, jti: str) -> None:
    """Отзыв токена при выходе пользователя (FR-06)."""
    store.revoke_token(jti)


def is_token_revoked(store: InMemoryStore, jti: str) -> bool:
    """Проверка, был ли токен отозван (FR-06)."""
    return store.is_token_revoked(jti)
