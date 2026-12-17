"""Юнит-тесты бизнес-логики подписок (FR-03, FR-04, NFR-04)."""
from datetime import date

import pytest

from app.db.memory import InMemoryStore
from app.services import subscriptions_service


@pytest.fixture()
def store():
    return InMemoryStore()


@pytest.fixture()
def user_id(store):
    user = store.add_user({"id": store.next_user_id(), "email": "a@test.com", "password": "hash"})
    return user["id"]


def test_create_subscription_defaults_to_active(store, user_id):
    sub = subscriptions_service.create_subscription(
        store, user_id, "Netflix", 10.0, "month", date(2026, 1, 1)
    )

    assert store.get_subscription(sub["id"]) == sub
    assert sub["status"] == "active"
    assert sub["user_id"] == user_id
    assert sub["start_date"] == date(2026, 1, 1)


@pytest.mark.parametrize("period", ["week", "month", "year"])
def test_create_subscription_valid_periods(store, user_id, period):
    sub = subscriptions_service.create_subscription(
        store, user_id, "Service", 5.0, period, date(2026, 1, 1)
    )

    assert sub["period"] == period


def test_create_subscription_invalid_period_raises(store, user_id):
    with pytest.raises(subscriptions_service.InvalidPeriodError):
        subscriptions_service.create_subscription(
            store, user_id, "Service", 5.0, "day", date(2026, 1, 1)
        )


def test_list_subscriptions_excludes_deleted(store, user_id):
    first = subscriptions_service.create_subscription(
        store, user_id, "A", 5.0, "month", date(2026, 1, 1)
    )
    second = subscriptions_service.create_subscription(
        store, user_id, "B", 7.0, "week", date(2026, 1, 1)
    )
    subscriptions_service.soft_delete(store, user_id, first["id"])

    visible = subscriptions_service.list_subscriptions(store, user_id)

    assert [s["id"] for s in visible] == [second["id"]]


def test_update_status_to_paused(store, user_id):
    sub = subscriptions_service.create_subscription(
        store, user_id, "A", 5.0, "month", date(2026, 1, 1)
    )

    updated = subscriptions_service.update_status(store, user_id, sub["id"], "paused")

    assert updated["status"] == "paused"
    assert store.get_subscription(sub["id"])["status"] == "paused"


def test_update_status_invalid_status_raises(store, user_id):
    sub = subscriptions_service.create_subscription(
        store, user_id, "A", 5.0, "month", date(2026, 1, 1)
    )

    with pytest.raises(subscriptions_service.InvalidStatusError):
        subscriptions_service.update_status(store, user_id, sub["id"], "deleted")


def test_update_status_not_found_raises(store, user_id):
    with pytest.raises(subscriptions_service.SubscriptionNotFoundError):
        subscriptions_service.update_status(store, user_id, 999, "paused")


def test_update_status_of_other_user_raises(store, user_id):
    other = store.add_user(
        {"id": store.next_user_id(), "email": "b@test.com", "password": "hash"}
    )
    sub = subscriptions_service.create_subscription(
        store, user_id, "A", 5.0, "month", date(2026, 1, 1)
    )

    with pytest.raises(subscriptions_service.SubscriptionNotFoundError):
        subscriptions_service.update_status(store, other["id"], sub["id"], "paused")


def test_soft_delete_marks_deleted_but_keeps_record(store, user_id):
    sub = subscriptions_service.create_subscription(
        store, user_id, "A", 5.0, "month", date(2026, 1, 1)
    )

    deleted = subscriptions_service.soft_delete(store, user_id, sub["id"])

    assert deleted["status"] == "deleted"
    assert store.get_subscription(sub["id"])["status"] == "deleted"  # FR-04: запись не удаляется


def test_soft_delete_not_found_raises(store, user_id):
    with pytest.raises(subscriptions_service.SubscriptionNotFoundError):
        subscriptions_service.soft_delete(store, user_id, 999)
