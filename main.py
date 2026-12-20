"""
main.py - FastAPI backend + static HTML frontend server for GharStay.

Run locally:
    uvicorn main:app --reload

Then open:
    http://127.0.0.1:8000        -> GharStay website
    http://127.0.0.1:8000/docs   -> Interactive API docs (Swagger UI)
"""

import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from auth import (
    create_session,
    delete_session,
    get_user_by_token,
    hash_password,
    verify_password,
)
from booking_logic import (
    compute_preference_score,
    has_overlapping_booking,
    validate_date_range,
)
from database import get_connection, init_db
from seed import seed_if_empty

STATIC_DIR = Path(__file__).parent / "static"


# Run database setup + demo seed once when the server starts.
@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    seed_if_empty()
    yield


app = FastAPI(title="GharStay API", version="1.0.0", lifespan=lifespan)

# Serve CSS, JS, and images from /static
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ---------------------------------------------------------------------------
# Request Body Schemas (Pydantic validates incoming JSON automatically!)
# ---------------------------------------------------------------------------


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=6, max_length=100)
    role: Literal["host", "guest"]


class LoginRequest(BaseModel):
    email: str
    password: str


class CreateListingRequest(BaseModel):
    title: str = Field(min_length=4, max_length=120)
    city: str = Field(min_length=2, max_length=60)
    price_per_night: int = Field(gt=0, le=50000)
    food_type: Literal["veg", "non-veg", "jain"]
    languages: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=10, max_length=1000)
    amenities: str = Field(
        default="Private room, Attached bathroom, Home-cooked meals",
        max_length=240,
    )


class CreateBookingRequest(BaseModel):
    listing_id: int
    check_in: str
    check_out: str
    guests_count: int = Field(default=1, ge=1, le=4)
    guest_note: str = Field(default="", max_length=400)


class BookingDecisionRequest(BaseModel):
    decision: Literal["accept", "decline"]


class CreateReviewRequest(BaseModel):
    booking_id: int
    rating: int = Field(ge=1, le=5)
    comment: str = Field(min_length=5, max_length=600)


# ---------------------------------------------------------------------------
# Authentication Dependencies (reusable route guards)
# ---------------------------------------------------------------------------


def extract_token(authorization: Optional[str] = Header(default=None)) -> str:
    """Read 'Bearer <token>' from the HTTP Authorization header."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Please log in to continue.")
    return authorization.split(" ", 1)[1].strip()


def get_current_user(token: str = Depends(extract_token)) -> dict:
    """Return the logged-in user dict or raise HTTP 401."""
    conn = get_connection()
    try:
        user = get_user_by_token(conn, token)
    finally:
        conn.close()
    if not user:
        raise HTTPException(status_code=401, detail="Session expired. Please log in again.")
    return user


def require_host(user: dict = Depends(get_current_user)) -> dict:
    """Only allow users with role == 'host'."""
    if user["role"] != "host":
        raise HTTPException(status_code=403, detail="Only hosts can perform this action.")
    return user


def require_guest(user: dict = Depends(get_current_user)) -> dict:
    """Only allow users with role == 'guest'."""
    if user["role"] != "guest":
        raise HTTPException(status_code=403, detail="Only guests can perform this action.")
    return user


# ---------------------------------------------------------------------------
# Auth API Endpoints
# ---------------------------------------------------------------------------


@app.post("/api/auth/register")
def register(payload: RegisterRequest):
    email = payload.email.strip().lower()
    name = payload.name.strip()
    if "@" not in email:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="An account with this email already exists.")

        password_hash = hash_password(payload.password)
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (name, email, password_hash, payload.role),
        )
        user_id = cur.lastrowid
        conn.commit()

        token = create_session(conn, user_id)
        user = {
            "id": user_id,
            "name": name,
            "email": email,
            "role": payload.role,
        }
        return {"token": token, "user": user}
    finally:
        conn.close()


@app.post("/api/auth/login")
def login(payload: LoginRequest):
    email = payload.email.strip().lower()
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, name, email, password_hash, role FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        if not row or not verify_password(payload.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password.")

        token = create_session(conn, row["id"])
        return {
            "token": token,
            "user": {
                "id": row["id"],
                "name": row["name"],
                "email": row["email"],
                "role": row["role"],
            },
        }
    finally:
        conn.close()


@app.post("/api/auth/logout")
def logout(token: str = Depends(extract_token)):
    conn = get_connection()
    try:
        delete_session(conn, token)
    finally:
        conn.close()
    return {"message": "Logged out."}


@app.get("/api/auth/me")
def me(user: dict = Depends(get_current_user)):
    return user


# ---------------------------------------------------------------------------
# Listings, Search, Filter & Preference Ranking Endpoints
# ---------------------------------------------------------------------------


@app.get("/api/listings")
def list_listings(
    city: str = Query(default=""),
    check_in: str = Query(default=""),
    check_out: str = Query(default=""),
    food_type: str = Query(default=""),
    language: str = Query(default=""),
    max_price: Optional[int] = Query(default=None, gt=0),
    mode: Literal["rank", "strict"] = Query(default="rank"),
):
    """
    Search homestay listings.

    - If check_in and check_out are provided, listings with overlapping
      ACCEPTED bookings are automatically filtered out.
    - mode='rank' (default): scores every available listing by how well it
      matches your city, food, language, and budget preferences, and orders
      the best matches first!
    - mode='strict': only returns listings that strictly match every filter.
    """
    if bool(check_in) != bool(check_out):
        raise HTTPException(
            status_code=400,
            detail="Please provide both check-in and check-out dates.",
        )

    if check_in and check_out:
        try:
            validate_date_range(check_in, check_out)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                l.*,
                u.name AS host_name,
                ROUND(AVG(r.rating), 1) AS avg_rating,
                COUNT(r.id) AS review_count
            FROM listings l
            JOIN users u ON u.id = l.host_id
            LEFT JOIN reviews r ON r.listing_id = l.id
            GROUP BY l.id
            ORDER BY l.created_at DESC
            """
        ).fetchall()

        results = []
        for row in rows:
            item = dict(row)

            # Check date availability if the guest picked dates.
            if check_in and check_out:
                if has_overlapping_booking(conn, item["id"], check_in, check_out):
                    continue

            # Apply strict filters if requested.
            if mode == "strict":
                if city.strip() and city.strip().lower() not in item["city"].lower():
                    continue
                if food_type.strip() and item["food_type"].lower() != food_type.strip().lower():
                    continue
                if language.strip() and language.strip().lower() not in item["languages"].lower():
                    continue
                if max_price is not None and item["price_per_night"] > max_price:
                    continue

            score, reasons = compute_preference_score(
                item,
                preferred_city=city,
                preferred_food=food_type,
                preferred_language=language,
                max_price=max_price,
            )
            item["match_score"] = score
            item["match_reasons"] = reasons
            results.append(item)

        # Sort highest preference match first, then higher rating, then lower price.
        results.sort(
            key=lambda x: (
                x["match_score"],
                x["avg_rating"] or 0,
                -x["price_per_night"],
            ),
            reverse=True,
        )
        return results
    finally:
        conn.close()


@app.get("/api/listings/{listing_id}")
def get_listing(listing_id: int):
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT
                l.*,
                u.name AS host_name,
                ROUND(AVG(r.rating), 1) AS avg_rating,
                COUNT(r.id) AS review_count
            FROM listings l
            JOIN users u ON u.id = l.host_id
            LEFT JOIN reviews r ON r.listing_id = l.id
            WHERE l.id = ?
            GROUP BY l.id
            """,
            (listing_id,),
        ).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail="Listing not found.")

        listing = dict(row)

        reviews = conn.execute(
            """
            SELECT r.id, r.rating, r.comment, r.created_at, u.name AS guest_name
            FROM reviews r
            JOIN users u ON u.id = r.guest_id
            WHERE r.listing_id = ?
            ORDER BY r.created_at DESC
            """,
            (listing_id,),
        ).fetchall()
        listing["reviews"] = [dict(r) for r in reviews]

        # Public booked date ranges (no guest name or private info).
        booked_ranges = conn.execute(
            """
            SELECT check_in, check_out
            FROM bookings
            WHERE listing_id = ? AND status = 'accepted'
            ORDER BY check_in ASC
            """,
            (listing_id,),
        ).fetchall()
        listing["booked_ranges"] = [dict(b) for b in booked_ranges]

        return listing
    finally:
        conn.close()


@app.post("/api/listings", status_code=201)
def create_listing(payload: CreateListingRequest, host: dict = Depends(require_host)):
    conn = get_connection()
    try:
        cur = conn.execute(
            """
            INSERT INTO listings
                (host_id, title, city, price_per_night, food_type, languages, description, amenities)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                host["id"],
                payload.title.strip(),
                payload.city.strip(),
                payload.price_per_night,
                payload.food_type,
                payload.languages.strip(),
                payload.description.strip(),
                payload.amenities.strip(),
            ),
        )
        conn.commit()
        new_id = cur.lastrowid
        row = conn.execute("SELECT * FROM listings WHERE id = ?", (new_id,)).fetchone()
        return dict(row)
    finally:
        conn.close()


@app.get("/api/host/listings")
def get_host_listings(host: dict = Depends(require_host)):
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                l.*,
                ROUND(AVG(r.rating), 1) AS avg_rating,
                COUNT(DISTINCT r.id) AS review_count,
                COUNT(DISTINCT CASE WHEN b.status = 'pending' THEN b.id END) AS pending_requests
            FROM listings l
            LEFT JOIN reviews r ON r.listing_id = l.id
            LEFT JOIN bookings b ON b.listing_id = l.id
            WHERE l.host_id = ?
            GROUP BY l.id
            ORDER BY l.created_at DESC
            """,
            (host["id"],),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.delete("/api/listings/{listing_id}")
def delete_listing(listing_id: int, host: dict = Depends(require_host)):
    conn = get_connection()
    try:
        row = conn.execute("SELECT host_id FROM listings WHERE id = ?", (listing_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Listing not found.")
        if row["host_id"] != host["id"]:
            raise HTTPException(status_code=403, detail="You can only delete your own listings.")
        conn.execute("DELETE FROM listings WHERE id = ?", (listing_id,))
        conn.commit()
        return {"message": "Listing deleted."}
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Booking Request & Accept/Decline Endpoints (with Double-Booking Prevention)
# ---------------------------------------------------------------------------


@app.post("/api/bookings", status_code=201)
def create_booking(payload: CreateBookingRequest, guest: dict = Depends(require_guest)):
    try:
        _, _, nights = validate_date_range(payload.check_in, payload.check_out)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    conn = get_connection()
    try:
        listing = conn.execute(
            "SELECT id, price_per_night, title FROM listings WHERE id = ?",
            (payload.listing_id,),
        ).fetchone()
        if not listing:
            raise HTTPException(status_code=404, detail="Listing not found.")

        # Block booking requests that overlap with an already ACCEPTED booking.
        if has_overlapping_booking(conn, payload.listing_id, payload.check_in, payload.check_out):
            raise HTTPException(
                status_code=409,
                detail="Sorry, these dates are already booked for this room. Please choose different dates.",
            )

        total_price = nights * listing["price_per_night"]
        cur = conn.execute(
            """
            INSERT INTO bookings
                (listing_id, guest_id, check_in, check_out, guests_count, total_price, guest_note, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending')
            """,
            (
                payload.listing_id,
                guest["id"],
                payload.check_in,
                payload.check_out,
                payload.guests_count,
                total_price,
                payload.guest_note.strip(),
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM bookings WHERE id = ?", (cur.lastrowid,)).fetchone()
        result = dict(row)
        result["nights"] = nights
        return result
    finally:
        conn.close()


@app.get("/api/bookings/my")
def get_my_bookings(guest: dict = Depends(require_guest)):
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                b.*,
                l.title AS listing_title,
                l.city AS listing_city,
                l.food_type AS listing_food_type,
                u.name AS host_name,
                r.id AS review_id,
                r.rating AS review_rating,
                r.comment AS review_comment
            FROM bookings b
            JOIN listings l ON l.id = b.listing_id
            JOIN users u ON u.id = l.host_id
            LEFT JOIN reviews r ON r.booking_id = b.id
            WHERE b.guest_id = ?
            ORDER BY b.created_at DESC
            """,
            (guest["id"],),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


@app.get("/api/host/bookings")
def get_host_bookings(host: dict = Depends(require_host)):
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                b.*,
                l.title AS listing_title,
                l.city AS listing_city,
                u.name AS guest_name,
                u.email AS guest_email
            FROM bookings b
            JOIN listings l ON l.id = b.listing_id
            JOIN users u ON u.id = b.guest_id
            WHERE l.host_id = ?
            ORDER BY
                CASE b.status WHEN 'pending' THEN 0 WHEN 'accepted' THEN 1 ELSE 2 END,
                b.check_in ASC
            """,
            (host["id"],),
        ).fetchall()

        results = []
        for row in rows:
            item = dict(row)
            if item["status"] == "pending":
                item["conflicts_with_accepted"] = has_overlapping_booking(
                    conn,
                    item["listing_id"],
                    item["check_in"],
                    item["check_out"],
                    exclude_booking_id=item["id"],
                )
            else:
                item["conflicts_with_accepted"] = False
            results.append(item)
        return results
    finally:
        conn.close()


@app.post("/api/bookings/{booking_id}/decision")
def decide_booking(
    booking_id: int,
    payload: BookingDecisionRequest,
    host: dict = Depends(require_host),
):
    conn = get_connection()
    try:
        # BEGIN IMMEDIATE locks writes briefly so two concurrent accepts
        # can NEVER slip past the overlap check at the same time.
        conn.execute("BEGIN IMMEDIATE")

        booking = conn.execute(
            """
            SELECT b.*, l.host_id
            FROM bookings b
            JOIN listings l ON l.id = b.listing_id
            WHERE b.id = ?
            """,
            (booking_id,),
        ).fetchone()

        if not booking:
            conn.rollback()
            raise HTTPException(status_code=404, detail="Booking not found.")
        if booking["host_id"] != host["id"]:
            conn.rollback()
            raise HTTPException(status_code=403, detail="You can only manage bookings for your own rooms.")
        if booking["status"] != "pending":
            conn.rollback()
            raise HTTPException(status_code=400, detail=f"Booking is already {booking['status']}.")

        new_status = "accepted" if payload.decision == "accept" else "declined"

        if new_status == "accepted":
            if has_overlapping_booking(
                conn,
                booking["listing_id"],
                booking["check_in"],
                booking["check_out"],
                exclude_booking_id=booking_id,
            ):
                conn.rollback()
                raise HTTPException(
                    status_code=409,
                    detail="Cannot accept: another accepted booking already overlaps with these dates.",
                )

        conn.execute(
            "UPDATE bookings SET status = ? WHERE id = ?",
            (new_status, booking_id),
        )
        conn.commit()
        return {"id": booking_id, "status": new_status}
    except sqlite3.Error as exc:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Reviews Endpoints
# ---------------------------------------------------------------------------


@app.post("/api/reviews", status_code=201)
def create_review(payload: CreateReviewRequest, guest: dict = Depends(require_guest)):
    conn = get_connection()
    try:
        booking = conn.execute(
            "SELECT * FROM bookings WHERE id = ?",
            (payload.booking_id,),
        ).fetchone()

        if not booking:
            raise HTTPException(status_code=404, detail="Booking not found.")
        if booking["guest_id"] != guest["id"]:
            raise HTTPException(status_code=403, detail="You can only review your own stays.")
        if booking["status"] != "accepted":
            raise HTTPException(status_code=400, detail="Only accepted stays can be reviewed.")

        existing = conn.execute(
            "SELECT id FROM reviews WHERE booking_id = ?",
            (payload.booking_id,),
        ).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="You have already reviewed this stay.")

        cur = conn.execute(
            """
            INSERT INTO reviews (booking_id, listing_id, guest_id, rating, comment)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                payload.booking_id,
                booking["listing_id"],
                guest["id"],
                payload.rating,
                payload.comment.strip(),
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM reviews WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Frontend HTML Page Routes (plain HTML/CSS/JS served directly by FastAPI)
# ---------------------------------------------------------------------------


@app.get("/")
def serve_home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/auth")
def serve_auth():
    return FileResponse(STATIC_DIR / "auth.html")


@app.get("/listing/{listing_id}")
def serve_listing(listing_id: int):
    return FileResponse(STATIC_DIR / "listing.html")


@app.get("/host")
def serve_host():
    return FileResponse(STATIC_DIR / "host.html")


@app.get("/bookings")
def serve_bookings():
    return FileResponse(STATIC_DIR / "bookings.html")
