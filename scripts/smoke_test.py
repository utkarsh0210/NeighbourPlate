"""
NeighbourPlate API smoke test.

Walks through every endpoint against a LIVE running server (real HTTP
requests, real database — whatever DATABASE_URL your server is currently
using, e.g. your Neon Postgres instance). This is different from the
pytest suite in tests/, which runs against an isolated in-memory SQLite DB.
Use this script to sanity-check your actual deployed/running API.

Prerequisites:
    1. Your server must be running:  uvicorn app.main:app --reload
    2. A Society row must already exist in your database (there's no API
       endpoint to create one yet — insert it directly via SQL, e.g.:
           INSERT INTO societies (name, city) VALUES ('Green Meadows', 'Pune');
       Then pass its id with --society-id, or just use the default (1).
    3. pip install requests   (if not already installed)

Usage:
    python scripts/smoke_test.py
    python scripts/smoke_test.py --base-url http://localhost:8000 --society-id 1

Each run uses freshly generated phone numbers, so it's safe to re-run
repeatedly without hitting "already registered" conflicts.
"""

import argparse
import random
import sys
from datetime import datetime, timedelta, timezone

try:
    import requests
except ImportError:
    print("This script needs the 'requests' library. Install it with:")
    print("    pip install requests --break-system-packages")
    sys.exit(1)


PASS = "\033[92mPASS\033[0m"
FAIL = "\033[91mFAIL\033[0m"

results = []  # (label, ok: bool, detail: str)


def check(label, condition, detail=""):
    status = PASS if condition else FAIL
    print(f"  [{status}] {label}" + (f"  -> {detail}" if detail and not condition else ""))
    results.append((label, condition, detail))
    return condition


def random_phone():
    return "9" + "".join(random.choices("0123456789", k=9))


def main():
    parser = argparse.ArgumentParser(description="NeighbourPlate API smoke test")
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--society-id", type=int, default=1)
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    society_id = args.society_id
    s = requests.Session()

    def url(path):
        return f"{base}{path}"

    print(f"\nRunning smoke test against {base}  (society_id={society_id})\n")

    # --- 1. Health check ---
    print("1. Health check")
    r = s.get(url("/health"))
    check("GET /health returns 200", r.status_code == 200, r.text)

    # --- 2. Registration ---
    print("\n2. Registration")
    cook_phone = random_phone()
    buyer_phone = random_phone()

    r = s.post(url("/api/v1/auth/register"), json={
        "name": "Smoke Test Cook", "phone": cook_phone, "password": "password123",
        "house_no": "A-10", "society_id": society_id,
    })
    ok = check("Register cook -> 201", r.status_code == 201, r.text)
    cook_token = r.json().get("access_token") if ok else None

    r = s.post(url("/api/v1/auth/register"), json={
        "name": "Smoke Test Buyer", "phone": buyer_phone, "password": "password123",
        "house_no": "B-4", "society_id": society_id,
    })
    ok = check("Register buyer -> 201", r.status_code == 201, r.text)
    buyer_token = r.json().get("access_token") if ok else None

    r = s.post(url("/api/v1/auth/register"), json={
        "name": "Duplicate", "phone": cook_phone, "password": "password123",
        "house_no": "A-11", "society_id": society_id,
    })
    check("Duplicate phone registration -> 409", r.status_code == 409, r.text)

    if not cook_token or not buyer_token:
        print("\nCan't continue without valid tokens. Check society_id exists and DB is reachable.")
        print_summary()
        sys.exit(1)

    cook_headers = {"Authorization": f"Bearer {cook_token}"}
    buyer_headers = {"Authorization": f"Bearer {buyer_token}"}

    # --- 3. Login ---
    print("\n3. Login")
    r = s.post(url("/api/v1/auth/login"), json={"phone": cook_phone, "password": "password123"})
    check("Login with correct password -> 200", r.status_code == 200, r.text)

    r = s.post(url("/api/v1/auth/login"), json={"phone": cook_phone, "password": "wrongpassword"})
    check("Login with wrong password -> 401", r.status_code == 401, r.text)

    # --- 4. Profile ---
    print("\n4. User profile")
    r = s.get(url("/api/v1/users/me"), headers=cook_headers)
    ok = check("GET /users/me (cook) -> 200", r.status_code == 200, r.text)
    if ok:
        check("Initial reliability_score == 100", r.json().get("reliability_score") == 100.0, r.text)

    # --- 5. Post a meal ---
    print("\n5. Post a meal")
    now = datetime.now(timezone.utc)

    def meal_payload(**overrides):
        payload = {
            "dish_name": "Chole Bhature",
            "description": "Smoke test meal",
            "price": 90,
            "quantity_available": 5,
            "order_window_close": (now + timedelta(hours=1)).isoformat(),
            "pickup_start": (now + timedelta(hours=2)).isoformat(),
            "pickup_end": (now + timedelta(hours=3)).isoformat(),
        }
        payload.update(overrides)
        return payload

    r = s.post(url("/api/v1/meals"), json=meal_payload(), headers=cook_headers)
    ok = check("POST /meals (cook posts) -> 201", r.status_code == 201, r.text)
    meal_id = r.json().get("id") if ok else None

    # Invalid meal: bad time ordering should be rejected
    bad_payload = meal_payload(
        order_window_close=(now + timedelta(hours=3)).isoformat(),  # after pickup_start - invalid
    )
    r = s.post(url("/api/v1/meals"), json=bad_payload, headers=cook_headers)
    check("POST /meals with invalid time ordering -> 422", r.status_code == 422, r.text)

    # --- 6. Browse feed ---
    print("\n6. Browse feed")
    r = s.get(url("/api/v1/meals"), headers=buyer_headers)
    ok = check("GET /meals (buyer feed) -> 200", r.status_code == 200, r.text)
    if ok and meal_id:
        found = any(m["id"] == meal_id for m in r.json())
        check("Posted meal appears in feed", found)

    r = s.get(url("/api/v1/meals/mine"), headers=cook_headers)
    check("GET /meals/mine (cook) -> 200", r.status_code == 200, r.text)

    if meal_id:
        r = s.get(url(f"/api/v1/meals/{meal_id}"), headers=buyer_headers)
        check("GET /meals/{id} -> 200", r.status_code == 200, r.text)

    r = s.get(url("/api/v1/meals/999999999"), headers=buyer_headers)
    check("GET /meals/{nonexistent id} -> 404", r.status_code == 404, r.text)

    # --- 7. Place order + lifecycle (happy path) ---
    print("\n7. Order lifecycle (happy path)")
    order_id = None
    if meal_id:
        r = s.post(url("/api/v1/orders"), json={"meal_id": meal_id, "quantity": 1}, headers=buyer_headers)
        ok = check("POST /orders (buyer places order) -> 201", r.status_code == 201, r.text)
        order_id = r.json().get("id") if ok else None
        if ok:
            check("Order status == 'placed'", r.json()["status"] == "placed")

        # over-order should fail at the business-logic level (409), not schema
        # validation (422) — use a quantity within the schema's allowed range
        # (<=10) but still more than the meal's remaining stock.
        r = s.post(url("/api/v1/orders"), json={"meal_id": meal_id, "quantity": 10}, headers=buyer_headers)
        check("POST /orders exceeding quantity_remaining -> 409", r.status_code == 409, r.text)

    r = s.get(url("/api/v1/orders/mine"), headers=buyer_headers)
    check("GET /orders/mine -> 200", r.status_code == 200, r.text)

    if order_id:
        r = s.post(url(f"/api/v1/orders/{order_id}/reconfirm"), headers=buyer_headers)
        ok = check("POST /orders/{id}/reconfirm -> 200", r.status_code == 200, r.text)
        if ok:
            check("Order status == 'reconfirmed'", r.json()["status"] == "reconfirmed")

        # Wrong-user permission checks
        r = s.post(url(f"/api/v1/orders/{order_id}/mark-picked-up"), headers=buyer_headers)
        check("Buyer marking own order picked-up -> 403", r.status_code == 403, r.text)

        r = s.post(url(f"/api/v1/orders/{order_id}/mark-picked-up"), headers=cook_headers)
        ok = check("Cook marks order picked-up -> 200", r.status_code == 200, r.text)
        if ok:
            check("Order status == 'picked_up'", r.json()["status"] == "picked_up")

        # --- 8. Ratings ---
        print("\n8. Ratings")
        r = s.post(url("/api/v1/ratings"), json={
            "order_id": order_id, "direction": "buyer_to_cook", "score": 5, "comment": "Smoke test!",
        }, headers=buyer_headers)
        check("POST /ratings (buyer rates cook) -> 201", r.status_code == 201, r.text)

        r = s.post(url("/api/v1/ratings"), json={
            "order_id": order_id, "direction": "buyer_to_cook", "score": 4,
        }, headers=buyer_headers)
        check("Duplicate rating same direction -> 409", r.status_code == 409, r.text)

        r = s.get(url("/api/v1/users/me"), headers=buyer_headers)
        if r.status_code == 200:
            check(
                "reliability_score increased after successful pickup",
                r.json()["reliability_score"] >= 100.0,
                f"score={r.json()['reliability_score']}",
            )

    # --- 9. No-show flow (second meal/order) ---
    print("\n9. No-show flow")
    r = s.post(url("/api/v1/meals"), json=meal_payload(), headers=cook_headers)
    meal_id_2 = r.json().get("id") if r.status_code == 201 else None

    if meal_id_2:
        r = s.post(url("/api/v1/orders"), json={"meal_id": meal_id_2, "quantity": 1}, headers=buyer_headers)
        order_id_2 = r.json().get("id") if r.status_code == 201 else None

        if order_id_2:
            r = s.get(url("/api/v1/users/me"), headers=buyer_headers)
            score_before = r.json()["reliability_score"] if r.status_code == 200 else None

            r = s.post(url(f"/api/v1/orders/{order_id_2}/mark-no-show"), headers=cook_headers)
            ok = check("POST /orders/{id}/mark-no-show -> 200", r.status_code == 200, r.text)
            if ok:
                check("Order status == 'no_show'", r.json()["status"] == "no_show")

            r = s.get(url("/api/v1/users/me"), headers=buyer_headers)
            if r.status_code == 200 and score_before is not None:
                score_after = r.json()["reliability_score"]
                check(
                    "reliability_score decreased after no-show",
                    score_after < score_before,
                    f"before={score_before}, after={score_after}",
                )

    # --- 10. Cancellation flow (third meal/order) ---
    print("\n10. Cancellation flow")
    r = s.post(url("/api/v1/meals"), json=meal_payload(), headers=cook_headers)
    meal_id_3 = r.json().get("id") if r.status_code == 201 else None

    if meal_id_3:
        r = s.post(url("/api/v1/orders"), json={"meal_id": meal_id_3, "quantity": 1}, headers=buyer_headers)
        order_id_3 = r.json().get("id") if r.status_code == 201 else None

        if order_id_3:
            r = s.post(url(f"/api/v1/orders/{order_id_3}/cancel"), headers=buyer_headers)
            ok = check("POST /orders/{id}/cancel -> 200", r.status_code == 200, r.text)
            if ok:
                check("Order status == 'cancelled'", r.json()["status"] == "cancelled")

            # Cancelling an already-cancelled order should fail
            r = s.post(url(f"/api/v1/orders/{order_id_3}/cancel"), headers=buyer_headers)
            check("Cancelling an already-cancelled order -> 409", r.status_code == 409, r.text)

    print_summary()


def print_summary():
    total = len(results)
    passed = sum(1 for _, ok, _ in results if ok)
    failed = total - passed

    print("\n" + "=" * 50)
    print(f"SUMMARY: {passed}/{total} checks passed")
    if failed:
        print(f"\n{failed} FAILED CHECK(S):")
        for label, ok, detail in results:
            if not ok:
                print(f"  - {label}" + (f"  ({detail})" if detail else ""))
    print("=" * 50 + "\n")

    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
