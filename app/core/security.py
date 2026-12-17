"""Криптографические примитивы: bcrypt-хеширование паролей и JWT (FR-01, FR-02).

Используется библиотека bcrypt напрямую (без passlib) — это устраняет
известную несовместимость новых версий bcrypt с passlib.
"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import bcrypt
import jwt

from app.core.config import settings


def hash_password(password: str) -> str:
    """Возвращает bcrypt-хеш пароля (FR-01: пароль никогда не хранится в открытом виде)."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Проверяет пароль против сохраненного bcrypt-хеша."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user_id: int) -> str:
    """Создает JWT-токен доступа (FR-02). Полезная нагрузка: sub, jti, exp."""
    payload = {
        "sub": str(user_id),
        "jti": uuid4().hex,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict:
    """Декодирует и проверяет подпись/срок действия JWT.

    Бросает jwt.ExpiredSignatureError и jwt.InvalidTokenError —
    их обрабатывает зависимость get_current_user.
    """
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
