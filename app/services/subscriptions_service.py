"""Бизнес-логика управления подписками (FR-03, FR-04, NFR-04)."""

VALID_PERIODS = ("week", "month", "year")
MANAGEABLE_STATUSES = ("active", "paused")


class InvalidPeriodError(Exception):
    """Недопустимый период подписки (FR-03 -> 400)."""


class InvalidStatusError(Exception):
    """Недопустимый целевой статус (-> 400)."""


class SubscriptionNotFoundError(Exception):
    """Подписка не найдена у текущего пользователя (-> 404)."""


def create_subscription(
    store,
    user_id: int,
    title: str,
    amount: float,
    period: str,
    start_date,
) -> dict:
    """Создание подписки. Период строго week/month/year (FR-03), статус — active."""
    if period not in VALID_PERIODS:
        raise InvalidPeriodError(
            f"Invalid period. Allowed: {', '.join(VALID_PERIODS)}"
        )
    subscription = {
        "id": store.next_subscription_id(),
        "user_id": user_id,
        "title": title,
        "amount": amount,
        "period": period,
        "start_date": start_date,
        "status": "active",
    }
    return store.add_subscription(subscription)


def list_subscriptions(store, user_id: int) -> list[dict]:
    """Список подписок пользователя без удаленных (FR-04)."""
    return [
        s for s in store.subscriptions_for_user(user_id) if s["status"] != "deleted"
    ]


def update_status(store, user_id: int, subscription_id: int, new_status: str) -> dict:
    """Перевод подписки между статусами active и paused."""
    if new_status not in MANAGEABLE_STATUSES:
        raise InvalidStatusError(
            f"Invalid status. Allowed: {', '.join(MANAGEABLE_STATUSES)}"
        )
    subscription = _get_owned_subscription(store, user_id, subscription_id)
    subscription["status"] = new_status
    return subscription


def soft_delete(store, user_id: int, subscription_id: int) -> dict:
    """Мягкое удаление (FR-04): запись остается в БД со статусом deleted."""
    subscription = _get_owned_subscription(store, user_id, subscription_id)
    subscription["status"] = "deleted"
    return subscription


def _get_owned_subscription(store, user_id: int, subscription_id: int) -> dict:
    """Подписка должна существовать и принадлежать текущему пользователю (NFR-04)."""
    subscription = store.get_subscription(subscription_id)
    if subscription is None or subscription["user_id"] != user_id:
        raise SubscriptionNotFoundError("Subscription not found")
    return subscription
