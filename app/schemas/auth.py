"""Pydantic-схемы аутентификации (RLR-02: строгая валидация входных данных)."""
from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """Тело запроса регистрации (FR-01)."""

    email: EmailStr
    password: str = Field(min_length=8)


class UserLogin(BaseModel):
    """Тело запроса авторизации (FR-02)."""

    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Ответ с JWT-токеном (FR-02)."""

    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """Данные текущего пользователя (эндпоинт GET /auth/me)."""

    id: int
    email: str


class MessageResponse(BaseModel):
    """Простейший ответ с сообщением."""

    message: str
