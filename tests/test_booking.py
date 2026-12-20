"""
tests/test_booking.py - Automated tests for GharStay booking & overlap rules.

Run with:
    pytest -v
"""

import sys
from pathlib import Path

# Ensure the project root is importable whether you run `pytest` or `python -m pytest`.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient

from booking_logic import compute_preference_score, dates_overlap, validate_date_range
from database import init_db
from main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Create a fresh temporary SQLite database for each test."""
    db_file = tmp_path / "test_gharstay.db"
    monkeypatch.setenv("GHARSTAY_DB_PATH", str(db_file))
    init_db()
    with TestClient(app) as test_client:
        yield test_client


# --- Pure unit tests for date overlap logic ---


def test_dates_overlap_partial():
    assert dates_overlap("2026-05-10", "2026-05-14", "2026-05-12", "2026-05-16") is True


def test_dates_overlap_contained():
    assert dates_overlap("2026-05-10", "2026-05-20", "2026-05-12", "2026-05-15") is True


def test_dates_overlap_exact_same():
    assert dates_overlap("2026-05-10", "2026-05-13", "2026-05-10", "2026-05-13") is True


def test_back_to_back_stays_do_not_overlap():
    # Guest A checks out on May 13 morning; Guest B checks in on May 13 -> allowed!
    assert dates_overlap("2026-05-10", "2026-05-13", "2026-05-13", "2026-05-16") is False


def test_separate_stays_do_not_overlap():
    assert dates_overlap("2026-05-01", "2026-05-04", "2026-05-10", "2026-05-13") is False


def test_validate_date_range_rejects_invalid_order():
    with pytest.raises(ValueError):
        validate_date_range("2026-05-15", "2026-05-15")
    with pytest.raises(ValueError):
        validate_date_range("2026-05-16", "2026-05-12")


def test_preference_score_orders_best_match_first():
    exact = {
        "city": "Jaipur",
        "food_type": "jain",
        "languages": "Hindi, Gujarati",
        "price_per_night": 1400,
        "avg_rating": 5.0,
    }
    partial = {
        "city": "Kochi",
        "food_type": "non-veg",
        "languages": "Malayalam, English",
        "price_per_night": 2200,
        "avg_rating": 4.0,
    }
    s_exact, reasons = compute_preference_score(exact, "Jaipur", "jain", "Gujarati", 1600)
    s_partial, _ = compute_preference_score(partial, "Jaipur", "jain", "Gujarati", 1600)
    assert s_exact > s_partial
    assert "City match" in reasons


# --- Integration tests for API double-booking prevention & roles ---


def register_user(client, name, email, role):
    res = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "password123", "role": role},
    )
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['token']}"}


def test_double_booking_is_blocked_on_accept(client):
    host_headers = register_user(client, "Host One", "host1@example.com", "host")
    g1_headers = register_user(client, "Guest One", "g1@example.com", "guest")
    g2_headers = register_user(client, "Guest Two", "g2@example.com", "guest")

    # Host creates a listing
    listing_res = client.post(
        "/api/listings",
        headers=host_headers,
        json={
            "title": "Cozy Test Room",
            "city": "Pune",
            "price_per_night": 1200,
            "food_type": "veg",
            "languages": "Marathi, English",
            "description": "Nice family room with attached bathroom and tasty home food.",
        },
    )
    assert listing_res.status_code == 201
    listing_id = listing_res.json()["id"]

    # Both guests submit overlapping PENDING requests
    b1 = client.post(
        "/api/bookings",
        headers=g1_headers,
        json={"listing_id": listing_id, "check_in": "2026-08-10", "check_out": "2026-08-14"},
    )
    b2 = client.post(
        "/api/bookings",
        headers=g2_headers,
        json={"listing_id": listing_id, "check_in": "2026-08-12", "check_out": "2026-08-16"},
    )
    assert b1.status_code == 201
    assert b2.status_code == 201

    # Host accepts the first booking -> succeeds
    acc1 = client.post(
        f"/api/bookings/{b1.json()['id']}/decision",
        headers=host_headers,
        json={"decision": "accept"},
    )
    assert acc1.status_code == 200
    assert acc1.json()["status"] == "accepted"

    # Host tries to accept the overlapping booking -> blocked with 409 Conflict!
    acc2 = client.post(
        f"/api/bookings/{b2.json()['id']}/decision",
        headers=host_headers,
        json={"decision": "accept"},
    )
    assert acc2.status_code == 409

    # A new guest request overlapping the accepted booking -> blocked immediately!
    b3_overlap = client.post(
        "/api/bookings",
        headers=g2_headers,
        json={"listing_id": listing_id, "check_in": "2026-08-13", "check_out": "2026-08-15"},
    )
    assert b3_overlap.status_code == 409

    # A back-to-back request starting on Aug 14 (checkout day) -> allowed!
    b4_adjacent = client.post(
        "/api/bookings",
        headers=g2_headers,
        json={"listing_id": listing_id, "check_in": "2026-08-14", "check_out": "2026-08-17"},
    )
    assert b4_adjacent.status_code == 201


def test_guest_cannot_create_listing_and_can_review_accepted_stay(client):
    host_headers = register_user(client, "Host A", "hosta@example.com", "host")
    guest_headers = register_user(client, "Guest A", "guesta@example.com", "guest")

    # Guest trying to create a listing -> forbidden (403)
    forbidden = client.post(
        "/api/listings",
        headers=guest_headers,
        json={
            "title": "Not Allowed Room",
            "city": "Goa",
            "price_per_night": 1000,
            "food_type": "veg",
            "languages": "English",
            "description": "Guests should never be allowed to create listings.",
        },
    )
    assert forbidden.status_code == 403

    # Host creates listing, guest books, host accepts, guest reviews
    listing_id = client.post(
        "/api/listings",
        headers=host_headers,
        json={
            "title": "Sunny Family Room",
            "city": "Mysuru",
            "price_per_night": 1300,
            "food_type": "veg",
            "languages": "Kannada, English",
            "description": "Warm home near the palace with filter coffee every morning.",
        },
    ).json()["id"]

    booking_id = client.post(
        "/api/bookings",
        headers=guest_headers,
        json={"listing_id": listing_id, "check_in": "2026-09-01", "check_out": "2026-09-03"},
    ).json()["id"]

    # Cannot review a pending booking
    early_review = client.post(
        "/api/reviews",
        headers=guest_headers,
        json={"booking_id": booking_id, "rating": 5, "comment": "Too early to review!"},
    )
    assert early_review.status_code == 400

    # Host accepts booking
    client.post(
        f"/api/bookings/{booking_id}/decision",
        headers=host_headers,
        json={"decision": "accept"},
    )

    # Now review succeeds (once)
    ok_review = client.post(
        "/api/reviews",
        headers=guest_headers,
        json={"booking_id": booking_id, "rating": 5, "comment": "Felt right at home and loved the food!"},
    )
    assert ok_review.status_code == 201

    dup_review = client.post(
        "/api/reviews",
        headers=guest_headers,
        json={"booking_id": booking_id, "rating": 4, "comment": "Trying to review twice."},
    )
    assert dup_review.status_code == 400
