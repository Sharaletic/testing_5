"""Общие зависимости FastAPI: хранилище и текущий пользователь (NFR-04)."""
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_token
from app.db.memory import InMemoryStore
from app.services import auth_service

bearer_scheme = HTTPBearer(auto_error=False)

# Единственный экземпляр хранилища на время жизни процесса (имитация БД)
_store = InMemoryStore()


def get_store() -> InMemoryStore:
    """Возвращает общее хранилище данных."""
    return _store


def reset_store() -> None:
    """Сброс состояния хранилища (используется тестами)."""
    _store.reset()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    store: InMemoryStore = Depends(get_store),
) -> dict:
    """Извлекает пользователя из Bearer JWT (NFR-04).

    Ошибки: отсутствует заголовок -> 401; просроченный/невалидный токен -> 401;
    токен отозван через logout (FR-06) -> 401.
    """
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        payload = decode_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    if auth_service.is_token_revoked(store, payload["jti"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token revoked")
    return {"user_id": int(payload["sub"])}
