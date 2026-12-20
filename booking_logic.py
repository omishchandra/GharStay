"""
booking_logic.py - Pure business rules for dates, overlap prevention, and ranking.

Keeping these rules in their own small file makes them super easy to:
  1. Read and understand without digging through web routes
  2. Test directly with pytest
"""

import sqlite3
from datetime import date, datetime
from typing import Optional


def parse_iso_date(date_str: str) -> date:
    """Parse a strict 'YYYY-MM-DD' date string or raise ValueError."""
    return datetime.strptime(date_str, "%Y-%m-%d").date()


def validate_date_range(check_in: str, check_out: str) -> tuple[date, date, int]:
    """
    Validate a booking date range.

    Returns (check_in_date, check_out_date, number_of_nights).
    Raises ValueError with a friendly message if invalid.
    """
    try:
        start = parse_iso_date(check_in)
        end = parse_iso_date(check_out)
    except ValueError as exc:
        raise ValueError("Dates must be in YYYY-MM-DD format.") from exc

    nights = (end - start).days
    if nights <= 0:
        raise ValueError("Check-out date must be after check-in date.")
    return start, end, nights


def dates_overlap(start_a: str, end_a: str, start_b: str, end_b: str) -> bool:
    """
    Return True if two stays [start_a, end_a) and [start_b, end_b) overlap.

    We treat stays as half-open intervals: a guest checks in on `start`
    and checks out on `end` morning. That means:

        Existing: [2026-05-10, 2026-05-13)
        New:                   [2026-05-13, 2026-05-15)  -> NO overlap! (Allowed)

        Existing: [2026-05-10, 2026-05-13)
        New:          [2026-05-12, 2026-05-15)           -> OVERLAP! (Blocked)

    The golden formula:
        start_a < end_b  AND  end_a > start_b
    """
    return start_a < end_b and end_a > start_b


def has_overlapping_booking(
    conn: sqlite3.Connection,
    listing_id: int,
    check_in: str,
    check_out: str,
    exclude_booking_id: Optional[int] = None,
) -> bool:
    """
    Check SQLite for any ACCEPTED booking on the same listing whose dates
    overlap with [check_in, check_out).
    """
    if exclude_booking_id is not None:
        row = conn.execute(
            """
            SELECT id FROM bookings
            WHERE listing_id = ?
              AND status = 'accepted'
              AND id != ?
              AND check_in < ?
              AND check_out > ?
            LIMIT 1
            """,
            (listing_id, exclude_booking_id, check_out, check_in),
        ).fetchone()
    else:
        row = conn.execute(
            """
            SELECT id FROM bookings
            WHERE listing_id = ?
              AND status = 'accepted'
              AND check_in < ?
              AND check_out > ?
            LIMIT 1
            """,
            (listing_id, check_out, check_in),
        ).fetchone()

    return row is not None


def compute_preference_score(
    listing: dict,
    preferred_city: str = "",
    preferred_food: str = "",
    preferred_language: str = "",
    max_price: Optional[int] = None,
) -> tuple[int, list[str]]:
    """
    Score a listing from 0 to 100 based on how well it matches guest preferences.
    Returns (score, match_reasons) so the UI can explain *why* a room ranked high.

    Weight breakdown:
      - City match:        40 points
      - Food preference:   25 points
      - Language match:    20 points
      - Within max budget: 10 points
      - Guest rating:       5 points (based on avg_rating out of 5)
    """
    score = 0
    reasons: list[str] = []

    city_pref = preferred_city.strip().lower()
    food_pref = preferred_food.strip().lower()
    lang_pref = preferred_language.strip().lower()

    if city_pref:
        if city_pref in listing["city"].lower():
            score += 40
            reasons.append("City match")
    else:
        # When no city filter is given, every city fits equally.
        score += 40

    if food_pref:
        if listing["food_type"].lower() == food_pref:
            score += 25
            reasons.append(f"{listing['food_type'].title()} food")
    else:
        score += 25

    if lang_pref:
        spoken = [item.strip().lower() for item in listing["languages"].split(",")]
        if any(lang_pref in item for item in spoken):
            score += 20
            reasons.append(f"Speaks {preferred_language.strip().title()}")
    else:
        score += 20

    if max_price is not None and max_price > 0:
        if listing["price_per_night"] <= max_price:
            score += 10
            reasons.append("Within budget")
    else:
        score += 10

    avg_rating = listing.get("avg_rating") or 0
    if avg_rating > 0:
        score += round(float(avg_rating))
        if avg_rating >= 4.5:
            reasons.append("Top rated")
    else:
        # New listings get a small neutral baseline of 3 so they stay discoverable.
        score += 3

    return min(score, 100), reasons
