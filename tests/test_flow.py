"""
End-to-end tests for the core NeighbourPlate flow.

Run with:  pytest -v   (from the backend/ directory)
"""

from datetime import datetime, timedelta, timezone


def _register(client, society_id, phone, house_no, name="Test User"):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "name": name,
            "phone": phone,
            "password": "password123",
            "house_no": house_no,
            "society_id": society_id,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


def _auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def _meal_payload(**overrides):
    now = datetime.now(timezone.utc)
    payload = {
        "dish_name": "Chole Bhature",
        "price": 90,
        "quantity_available": 5,
        "order_window_close": (now + timedelta(hours=1)).isoformat(),
        "pickup_start": (now + timedelta(hours=2)).isoformat(),
        "pickup_end": (now + timedelta(hours=3)).isoformat(),
    }
    payload.update(overrides)
    return payload


def test_register_and_login(client, society_id):
    token = _register(client, society_id, "1111111111", "A-10")
    assert token

    r = client.post("/api/v1/auth/login", json={"phone": "1111111111", "password": "password123"})
    assert r.status_code == 200
    assert "access_token" in r.json()

    r = client.post("/api/v1/auth/login", json={"phone": "1111111111", "password": "wrongpass"})
    assert r.status_code == 401


def test_duplicate_phone_registration_fails(client, society_id):
    _register(client, society_id, "1111111111", "A-10")
    r = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Another User",
            "phone": "1111111111",
            "password": "password123",
            "house_no": "A-11",
            "society_id": society_id,
        },
    )
    assert r.status_code == 409


def test_post_meal_and_view_feed(client, society_id):
    cook_token = _register(client, society_id, "1111111111", "A-10")
    buyer_token = _register(client, society_id, "2222222222", "B-4")

    r = client.post("/api/v1/meals", json=_meal_payload(), headers=_auth_headers(cook_token))
    assert r.status_code == 201
    assert r.json()["dish_name"] == "Chole Bhature"

    r = client.get("/api/v1/meals", headers=_auth_headers(buyer_token))
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_full_order_lifecycle_success(client, society_id):
    cook_token = _register(client, society_id, "1111111111", "A-10")
    buyer_token = _register(client, society_id, "2222222222", "B-4")

    r = client.post("/api/v1/meals", json=_meal_payload(), headers=_auth_headers(cook_token))
    meal_id = r.json()["id"]

    r = client.post(
        "/api/v1/orders", json={"meal_id": meal_id, "quantity": 1}, headers=_auth_headers(buyer_token)
    )
    assert r.status_code == 201
    order_id = r.json()["id"]
    assert r.json()["status"] == "placed"

    r = client.post(f"/api/v1/orders/{order_id}/reconfirm", headers=_auth_headers(buyer_token))
    assert r.status_code == 200
    assert r.json()["status"] == "reconfirmed"

    r = client.post(f"/api/v1/orders/{order_id}/mark-picked-up", headers=_auth_headers(cook_token))
    assert r.status_code == 200
    assert r.json()["status"] == "picked_up"

    r = client.post(
        "/api/v1/ratings",
        json={"order_id": order_id, "direction": "buyer_to_cook", "score": 5, "comment": "Great!"},
        headers=_auth_headers(buyer_token),
    )
    assert r.status_code == 201

    # duplicate rating in the same direction should fail
    r = client.post(
        "/api/v1/ratings",
        json={"order_id": order_id, "direction": "buyer_to_cook", "score": 4},
        headers=_auth_headers(buyer_token),
    )
    assert r.status_code == 409


def test_cook_can_list_orders_for_own_meal(client, society_id):
    cook_token = _register(client, society_id, "1111111111", "A-10")
    buyer_token = _register(client, society_id, "2222222222", "B-4")

    r = client.post("/api/v1/meals", json=_meal_payload(), headers=_auth_headers(cook_token))
    meal_id = r.json()["id"]
    r = client.post(
        "/api/v1/orders", json={"meal_id": meal_id, "quantity": 1}, headers=_auth_headers(buyer_token)
    )
    order_id = r.json()["id"]

    r = client.get(f"/api/v1/orders/for-meal/{meal_id}", headers=_auth_headers(cook_token))
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["id"] == order_id

    # A different user (not the cook) shouldn't be able to see this
    r = client.get(f"/api/v1/orders/for-meal/{meal_id}", headers=_auth_headers(buyer_token))
    assert r.status_code == 403


def test_no_show_lowers_reliability_score(client, society_id):
    cook_token = _register(client, society_id, "1111111111", "A-10")
    buyer_token = _register(client, society_id, "2222222222", "B-4")

    r = client.post("/api/v1/meals", json=_meal_payload(), headers=_auth_headers(cook_token))
    meal_id = r.json()["id"]

    r = client.post(
        "/api/v1/orders", json={"meal_id": meal_id, "quantity": 1}, headers=_auth_headers(buyer_token)
    )
    order_id = r.json()["id"]

    r = client.get("/api/v1/users/me", headers=_auth_headers(buyer_token))
    assert r.json()["reliability_score"] == 100.0

    r = client.post(f"/api/v1/orders/{order_id}/mark-no-show", headers=_auth_headers(cook_token))
    assert r.status_code == 200

    r = client.get("/api/v1/users/me", headers=_auth_headers(buyer_token))
    assert r.json()["reliability_score"] == 85.0


def test_buyer_cannot_mark_own_order_picked_up(client, society_id):
    cook_token = _register(client, society_id, "1111111111", "A-10")
    buyer_token = _register(client, society_id, "2222222222", "B-4")

    r = client.post("/api/v1/meals", json=_meal_payload(), headers=_auth_headers(cook_token))
    meal_id = r.json()["id"]
    r = client.post(
        "/api/v1/orders", json={"meal_id": meal_id, "quantity": 1}, headers=_auth_headers(buyer_token)
    )
    order_id = r.json()["id"]

    r = client.post(f"/api/v1/orders/{order_id}/mark-picked-up", headers=_auth_headers(buyer_token))
    assert r.status_code == 403


def test_cannot_order_more_than_available(client, society_id):
    cook_token = _register(client, society_id, "1111111111", "A-10")
    buyer_token = _register(client, society_id, "2222222222", "B-4")

    r = client.post(
        "/api/v1/meals",
        json=_meal_payload(quantity_available=2),
        headers=_auth_headers(cook_token),
    )
    meal_id = r.json()["id"]

    r = client.post(
        "/api/v1/orders", json={"meal_id": meal_id, "quantity": 5}, headers=_auth_headers(buyer_token)
    )
    assert r.status_code == 409


def test_repeated_no_shows_trigger_restriction(client, society_id):
    """After NO_SHOW_STRIKE_LIMIT (default 3) no-shows, the buyer should be restricted from ordering."""
    cook_token = _register(client, society_id, "1111111111", "A-10")
    buyer_token = _register(client, society_id, "2222222222", "B-4")

    for _ in range(3):
        r = client.post("/api/v1/meals", json=_meal_payload(), headers=_auth_headers(cook_token))
        meal_id = r.json()["id"]
        r = client.post(
            "/api/v1/orders", json={"meal_id": meal_id, "quantity": 1}, headers=_auth_headers(buyer_token)
        )
        order_id = r.json()["id"]
        client.post(f"/api/v1/orders/{order_id}/mark-no-show", headers=_auth_headers(cook_token))

    r = client.post("/api/v1/meals", json=_meal_payload(), headers=_auth_headers(cook_token))
    meal_id = r.json()["id"]
    r = client.post(
        "/api/v1/orders", json={"meal_id": meal_id, "quantity": 1}, headers=_auth_headers(buyer_token)
    )
    assert r.status_code == 403

    r = client.get("/api/v1/users/me", headers=_auth_headers(buyer_token))
    assert r.json()["is_order_restricted"] is True
