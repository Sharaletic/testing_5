"""Эндпоинты подписок: /api/v1/subscriptions (FR-03, FR-04, NFR-04)."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status

from app.db.memory import InMemoryStore
from app.dependencies import get_current_user, get_store
from app.schemas.subscriptions import SubscriptionCreate, SubscriptionResponse, SubscriptionUpdate
from app.services import subscriptions_service

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=SubscriptionResponse)
def create_subscription(
    sub: SubscriptionCreate,
    current_user: dict = Depends(get_current_user),
    store: InMemoryStore = Depends(get_store),
) -> dict:
    """Создание подписки: 201 при успехе, 400 при неверном периоде (FR-03)."""
    try:
        created = subscriptions_service.create_subscription(
            store,
            user_id=current_user["user_id"],
            title=sub.title,
            amount=sub.amount,
            period=sub.period,
            start_date=sub.start_date if sub.start_date is not None else date.today(),
        )
    except subscriptions_service.InvalidPeriodError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return created


@router.get("", response_model=list[SubscriptionResponse])
def list_subscriptions(
    current_user: dict = Depends(get_current_user),
    store: InMemoryStore = Depends(get_store),
) -> list[dict]:
    """Список подписок текущего пользователя (без удаленных)."""
    return subscriptions_service.list_subscriptions(store, current_user["user_id"])


@router.patch("/{subscription_id}", response_model=SubscriptionResponse)
def update_subscription_status(
    subscription_id: int,
    payload: SubscriptionUpdate,
    current_user: dict = Depends(get_current_user),
    store: InMemoryStore = Depends(get_store),
) -> dict:
    """Перевод подписки в статус active/paused; 404 если не найдена."""
    try:
        updated = subscriptions_service.update_status(
            store, current_user["user_id"], subscription_id, payload.status
        )
    except subscriptions_service.SubscriptionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return updated


@router.delete("/{subscription_id}", response_model=SubscriptionResponse)
def delete_subscription(
    subscription_id: int,
    current_user: dict = Depends(get_current_user),
    store: InMemoryStore = Depends(get_store),
) -> dict:
    """Мягкое удаление (FR-04): статус deleted, запись сохраняется; 404 если не найдена."""
    try:
        deleted = subscriptions_service.soft_delete(
            store, current_user["user_id"], subscription_id
        )
    except subscriptions_service.SubscriptionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return deleted
