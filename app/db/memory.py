"""Хранилище данных в памяти (имитация БД для учебного проекта).

Слой изолирован: сервисы работают с хранилищем только через его методы,
поэтому замену на реальную БД (например, SQLAlchemy) можно выполнить
без изменения бизнес-логики.
"""
from typing import Optional


class InMemoryStore:
    """Простейшее хранилище пользователей, подписок и отозванных токенов."""

    def __init__(self) -> None:
        self._users: list[dict] = []
        self._subscriptions: list[dict] = []
        self._revoked_jti: set[str] = set()
        self._user_seq = 0
        self._sub_seq = 0

    # --- Пользователи -------------------------------------------------

    def next_user_id(self) -> int:
        self._user_seq += 1
        return self._user_seq

    def add_user(self, user: dict) -> dict:
        self._users.append(user)
        return user

    def get_user_by_email(self, email: str) -> Optional[dict]:
        return next((u for u in self._users if u["email"] == email), None)

    def get_user_by_id(self, user_id: int) -> Optional[dict]:
        return next((u for u in self._users if u["id"] == user_id), None)

    # --- Подписки -----------------------------------------------------

    def next_subscription_id(self) -> int:
        self._sub_seq += 1
        return self._sub_seq

    def add_subscription(self, subscription: dict) -> dict:
        self._subscriptions.append(subscription)
        return subscription

    def get_subscription(self, subscription_id: int) -> Optional[dict]:
        return next((s for s in self._subscriptions if s["id"] == subscription_id), None)

    def subscriptions_for_user(self, user_id: int) -> list[dict]:
        return [s for s in self._subscriptions if s["user_id"] == user_id]

    # --- Отозванные токены (FR-06, logout) -----------------------------

    def revoke_token(self, jti: str) -> None:
        self._revoked_jti.add(jti)

    def is_token_revoked(self, jti: str) -> bool:
        return jti in self._revoked_jti

    # --- Тестирование ---------------------------------------------------

    def reset(self) -> None:
        """Полная очистка состояния (используется в тестах между сценариями)."""
        self._users.clear()
        self._subscriptions.clear()
        self._revoked_jti.clear()
        self._user_seq = 0
        self._sub_seq = 0
