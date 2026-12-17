"""Pydantic-схемы подписок и аналитики (RLR-02: строгая валидация входных данных)."""
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field


class SubscriptionCreate(BaseModel):
    """Тело запроса создания подписки (FR-03).

    Период валидируется бизнес-логикой (subscriptions_service), чтобы
    ошибка возвращала 400, а не 422 (RLR-01).
    """

    title: str = Field(min_length=1)
    amount: float = Field(gt=0)
    period: str
    start_date: Optional[date] = None  # None -> дата первого списания = сегодня


class SubscriptionUpdate(BaseModel):
    """Тело запроса изменения статуса (перевод active <-> paused)."""

    status: Literal["active", "paused"]


class SubscriptionResponse(BaseModel):
    """Подписка в ответах API (FR-04: статусы active, paused, deleted)."""

    id: int
    user_id: int
    title: str
    amount: float
    period: str
    start_date: date
    status: Literal["active", "paused", "deleted"]


class AnalyticsResponse(BaseModel):
    """Ответ аналитики расходов за период (FR-05)."""

    date_from: date
    date_to: date
    total_expenses: float
