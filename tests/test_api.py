from datetime import date

import bcrypt

from app.core.security import decode_token
from tests.conftest import TEST_EMAIL


# --- Auth -------------------------------------------------------------


def test_register_saves_user_with_hashed_password(client, api_store):
    response = client.post(
        "/api/v1/auth/register", json={"email": "a@test.com", "password": "password123"}
    )

    assert response.status_code == 201
    user = api_store.get_user_by_email("a@test.com")
    assert user is not None
    assert bcrypt.checkpw(b"password123", user["password"].encode())


def test_register_duplicate_email_returns_400(client, api_store):
    payload = {"email": "a@test.com", "password": "password123"}
    client.post("/api/v1/auth/register", json=payload)

    original = api_store.get_user_by_email(payload["email"]).copy()
    response = client.post("/api/v1/auth/register", json={**payload, "password": "different123"})

    assert response.status_code == 400
    assert response.json()["detail"] == "Email already exists"
    assert api_store._users == [original]


def test_register_invalid_email_returns_400(client, api_store):
    response = client.post(
        "/api/v1/auth/register", json={"email": "not-an-email", "password": "password123"}
    )

    assert response.status_code == 400  # RLR-01: 400 вместо 422
    assert response.json()["detail"][0]["loc"] == ["body", "email"]
    assert api_store.get_user_by_email("not-an-email") is None


def test_register_short_password_returns_400(client, api_store):
    response = client.post(
        "/api/v1/auth/register", json={"email": "a@test.com", "password": "short"}
    )

    assert response.status_code == 400
    assert response.json()["detail"][0]["loc"] == ["body", "password"]
    assert api_store.get_user_by_email("a@test.com") is None


def test_login_returns_token(client):
    client.post("/api/v1/auth/register", json={"email": "a@test.com", "password": "password123"})

    response = client.post(
        "/api/v1/auth/login", json={"email": "a@test.com", "password": "password123"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    profile = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert profile.status_code == 200
    assert profile.json()["email"] == "a@test.com"


def test_login_wrong_password_returns_401(client):
    client.post("/api/v1/auth/register", json={"email": "a@test.com", "password": "password123"})

    response = client.post(
        "/api/v1/auth/login", json={"email": "a@test.com", "password": "wrong_password"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password"}


def test_me_returns_current_user(client, auth_headers):
    response = client.get("/api/v1/auth/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["email"] == TEST_EMAIL


def test_me_without_token_returns_401(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


def test_me_with_garbage_token_returns_401(client):
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer garbage"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid token"}


def test_logout_revokes_token(client, auth_headers, api_store):
    response = client.post("/api/v1/auth/logout", headers=auth_headers)
    assert response.status_code == 200

    jti = decode_token(auth_headers["Authorization"].split()[1])["jti"]
    assert api_store.is_token_revoked(jti)

    after_logout = client.get("/api/v1/auth/me", headers=auth_headers)

    assert after_logout.status_code == 401  # FR-06: отозванный токен не работает
    assert after_logout.json()["detail"] == "Token revoked"


# --- Subscriptions ------------------------------------------------------


def test_create_subscription_saves_record(client, auth_headers, api_store):
    response = client.post(
        "/api/v1/subscriptions",
        headers=auth_headers,
        json={"title": "Netflix", "amount": 10.0, "period": "month", "start_date": "2026-01-01"},
    )

    assert response.status_code == 201
    body = response.json()
    owner = api_store.get_user_by_email(TEST_EMAIL)
    expected = {
        "id": body["id"], "user_id": owner["id"], "title": "Netflix",
        "amount": 10.0, "period": "month", "start_date": "2026-01-01", "status": "active",
    }
    assert body == expected
    assert api_store.subscriptions_for_user(owner["id"]) == [
        {**expected, "start_date": date(2026, 1, 1)}
    ]


def test_create_subscription_invalid_period_returns_400(client, auth_headers, api_store):
    response = client.post(
        "/api/v1/subscriptions",
        headers=auth_headers,
        json={"title": "Netflix", "amount": 10.0, "period": "day"},
    )

    assert response.status_code == 400
    assert "Invalid period" in response.json()["detail"]
    assert api_store._subscriptions == []


def test_create_subscription_without_token_returns_401(client, api_store):
    response = client.post(
        "/api/v1/subscriptions", json={"title": "Netflix", "amount": 10.0, "period": "month"}
    )

    assert response.status_code == 401  # NFR-04
    assert api_store._subscriptions == []


def test_list_subscriptions_only_own(client, auth_headers, register_and_login):
    client.post(
        "/api/v1/subscriptions",
        headers=auth_headers,
        json={"title": "Netflix", "amount": 10.0, "period": "month"},
    )
    other_headers = register_and_login("b@test.com")

    own = client.get("/api/v1/subscriptions", headers=auth_headers)
    foreign = client.get("/api/v1/subscriptions", headers=other_headers)

    assert len(own.json()) == 1
    assert foreign.json() == []  # NFR-04: чужие подписки недоступны


def test_patch_subscription_status(client, auth_headers, api_store):
    created = client.post(
        "/api/v1/subscriptions",
        headers=auth_headers,
        json={"title": "Netflix", "amount": 10.0, "period": "month"},
    ).json()

    response = client.patch(
        f"/api/v1/subscriptions/{created['id']}", headers=auth_headers, json={"status": "paused"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "paused"
    assert api_store.get_subscription(created["id"])["status"] == "paused"


def test_patch_missing_subscription_returns_404(client, auth_headers, api_store):
    response = client.patch(
        "/api/v1/subscriptions/999", headers=auth_headers, json={"status": "paused"}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Subscription not found"}
    assert api_store.get_subscription(999) is None


def test_delete_subscription_is_soft(client, auth_headers, api_store):
    created = client.post(
        "/api/v1/subscriptions",
        headers=auth_headers,
        json={"title": "Netflix", "amount": 10.0, "period": "month"},
    ).json()

    response = client.delete(f"/api/v1/subscriptions/{created['id']}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["status"] == "deleted"  # FR-04
    assert api_store.get_subscription(created["id"])["status"] == "deleted"
    visible = client.get("/api/v1/subscriptions", headers=auth_headers)
    assert visible.json() == []


def test_delete_missing_subscription_returns_404(client, auth_headers, api_store):
    response = client.delete("/api/v1/subscriptions/999", headers=auth_headers)

    assert response.status_code == 404
    assert response.json() == {"detail": "Subscription not found"}
    assert api_store.get_subscription(999) is None


# --- Analytics ----------------------------------------------------------


def test_expenses_for_period(client, auth_headers):
    client.post(
        "/api/v1/subscriptions",
        headers=auth_headers,
        json={"title": "A", "amount": 100.0, "period": "week", "start_date": "2026-01-01"},
    )
    client.post(
        "/api/v1/subscriptions",
        headers=auth_headers,
        json={"title": "B", "amount": 300.0, "period": "month", "start_date": "2026-01-01"},
    )

    response = client.get(
        "/api/v1/analytics/expenses",
        headers=auth_headers,
        params={"date_from": "2026-01-01", "date_to": "2026-01-31"},
    )

    assert response.status_code == 200
    body = response.json()
    # A: списания 1, 8, 15, 22, 29 января = 500; B: списание 1 января = 300
    assert body["total_expenses"] == 800.0


def test_expenses_invalid_range_returns_400(client, auth_headers):
    response = client.get(
        "/api/v1/analytics/expenses",
        headers=auth_headers,
        params={"date_from": "2026-02-01", "date_to": "2026-01-01"},
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "date_from must not be greater than date_to"}


def test_expenses_without_token_returns_401(client):
    response = client.get(
        "/api/v1/analytics/expenses", params={"date_from": "2026-01-01", "date_to": "2026-01-31"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


def test_expenses_wrong_date_format_returns_400(client, auth_headers):
    response = client.get(
        "/api/v1/analytics/expenses",
        headers=auth_headers,
        params={"date_from": "not-a-date", "date_to": "2026-01-31"},
    )

    assert response.status_code == 400  # RLR-01
    assert response.json()["detail"][0]["loc"] == ["query", "date_from"]
