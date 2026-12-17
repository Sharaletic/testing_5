import pytest

from tests.conftest import TEST_EMAIL, TEST_PASSWORD

SUBSCRIPTIONS = "/api/v1/subscriptions"
EXPENSES = "/api/v1/analytics/expenses"
JANUARY = {"date_from": "2026-01-01", "date_to": "2026-01-31"}
WEEKLY = {"title": "Музыка", "amount": 12.5, "period": "week", "start_date": "2026-01-01"}


def create_subscription(client, headers, **fields):
    response = client.post(SUBSCRIPTIONS, headers=headers, json={**WEEKLY, **fields})
    assert response.status_code == 201, response.text
    return response.json()


def assert_expenses(client, headers, total, period=JANUARY):
    response = client.get(EXPENSES, headers=headers, params=period)
    assert response.status_code == 200, response.text
    assert response.json() == {**period, "total_expenses": total}


def test_subscription_lifecycle_changes_list_and_expenses(client, auth_headers):
    weekly = create_subscription(client, auth_headers)
    monthly = create_subscription(client, auth_headers, title="Кино", period="month", amount=100)
    path = f"{SUBSCRIPTIONS}/{weekly['id']}"

    # В январе пять еженедельных списаний и одно ежемесячное.
    assert_expenses(client, auth_headers, 162.5)
    for status, total in [("paused", 100), ("active", 162.5)]:
        response = client.patch(path, headers=auth_headers, json={"status": status})
        assert response.status_code == 200, response.text
        visible = client.get(SUBSCRIPTIONS, headers=auth_headers).json()
        assert len(visible) == 2
        assert {**weekly, "status": status} in visible
        assert monthly in visible
        assert_expenses(client, auth_headers, total)

    deleted = client.delete(path, headers=auth_headers)
    assert deleted.status_code == 200, deleted.text
    assert client.get(SUBSCRIPTIONS, headers=auth_headers).json() == [monthly]
    assert_expenses(client, auth_headers, 100)


def test_two_users_manage_only_their_own_subscriptions(client, auth_headers, register_and_login):
    other_headers = register_and_login("second@test.com")
    owned = create_subscription(client, auth_headers)
    other = create_subscription(client, other_headers, title="Журнал", amount=40, period="month")
    path = f"{SUBSCRIPTIONS}/{owned['id']}"

    for method, options in [("PATCH", {"json": {"status": "paused"}}), ("DELETE", {})]:
        denied = client.request(method, path, headers=other_headers, **options)
        assert denied.status_code == 404
        assert denied.json() == {"detail": "Subscription not found"}
        assert client.get(SUBSCRIPTIONS, headers=auth_headers).json() == [owned]
        assert client.get(SUBSCRIPTIONS, headers=other_headers).json() == [other]
        assert_expenses(client, auth_headers, 62.5)
        assert_expenses(client, other_headers, 40)


def test_logout_prevents_changes_and_preserves_data_for_next_login(client, auth_headers):
    owned = create_subscription(client, auth_headers)
    logout = client.post("/api/v1/auth/logout", headers=auth_headers)
    assert logout.status_code == 200

    denied = client.delete(f"{SUBSCRIPTIONS}/{owned['id']}", headers=auth_headers)
    assert denied.status_code == 401
    assert denied.json() == {"detail": "Token revoked"}
    login = client.post("/api/v1/auth/login", json={"email": TEST_EMAIL, "password": TEST_PASSWORD})
    assert login.status_code == 200, login.text
    new_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.get(SUBSCRIPTIONS, headers=new_headers).json() == [owned]
    assert_expenses(client, new_headers, 62.5)


def test_monthly_and_yearly_charges_on_leap_day(client, auth_headers):
    create_subscription(client, auth_headers, period="month", start_date="2024-01-31", amount=15)
    create_subscription(client, auth_headers, period="year", start_date="2024-02-29", amount=200)
    for day, expected in [("2024-02-28", 0), ("2024-02-29", 215), ("2025-02-28", 215)]:
        assert_expenses(client, auth_headers, expected, {"date_from": day, "date_to": day})


@pytest.mark.parametrize("field,value", [("amount", 0), ("title", ""), ("start_date", "2026-02-30")])
def test_rejected_creation_preserves_existing_subscriptions(client, auth_headers, field, value):
    existing = create_subscription(client, auth_headers)
    rejected = client.post(SUBSCRIPTIONS, headers=auth_headers, json={**WEEKLY, field: value})
    assert rejected.status_code == 400
    assert rejected.json()["detail"][0]["loc"] == ["body", field]
    assert client.get(SUBSCRIPTIONS, headers=auth_headers).json() == [existing]
    assert_expenses(client, auth_headers, 62.5)


def test_invalid_status_preserves_active_subscription(client, auth_headers):
    existing = create_subscription(client, auth_headers)
    rejected = client.patch(
        f"{SUBSCRIPTIONS}/{existing['id']}", headers=auth_headers, json={"status": "deleted"}
    )
    assert rejected.status_code == 400
    assert rejected.json()["detail"][0]["loc"] == ["body", "status"]
    assert client.get(SUBSCRIPTIONS, headers=auth_headers).json() == [existing]
    assert_expenses(client, auth_headers, 62.5)
