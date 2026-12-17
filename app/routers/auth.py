"""Эндпоинты аутентификации: /api/v1/auth/* (FR-01, FR-02, FR-06)."""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from app.core.security import create_access_token, decode_token
from app.db.memory import InMemoryStore
from app.dependencies import bearer_scheme, get_current_user, get_store
from app.schemas.auth import MessageResponse, TokenResponse, UserCreate, UserLogin, UserResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=MessageResponse)
def register(user: UserCreate, store: InMemoryStore = Depends(get_store)) -> dict:
    """Регистрация: 201 при успехе, 400 при невалидном email/пароле или дубликате (FR-01)."""
    try:
        auth_service.register_user(store, user.email, user.password)
    except auth_service.EmailAlreadyExistsError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return {"message": "User registered successfully"}


@router.post("/login", response_model=TokenResponse)
def login(user: UserLogin, store: InMemoryStore = Depends(get_store)) -> dict:
    """Авторизация: JWT-токен при успехе, 401 при неверных данных (FR-02)."""
    try:
        user_row = auth_service.authenticate_user(store, user.email, user.password)
    except auth_service.InvalidCredentialsError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    return {"access_token": create_access_token(user_row["id"]), "token_type": "bearer"}


@router.post("/logout", response_model=MessageResponse)
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: dict = Depends(get_current_user),
    store: InMemoryStore = Depends(get_store),
) -> dict:
    """Выход: текущий JWT отзывается, повторное использование даст 401 (FR-06)."""
    jti = decode_token(credentials.credentials)["jti"]
    auth_service.revoke_token(store, jti)
    return {"message": "Logged out"}


@router.get("/me", response_model=UserResponse)
def me(
    current_user: dict = Depends(get_current_user),
    store: InMemoryStore = Depends(get_store),
) -> dict:
    """Данные текущего пользователя по его токену."""
    user_row = store.get_user_by_id(current_user["user_id"])
    if user_row is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return {"id": user_row["id"], "email": user_row["email"]}
