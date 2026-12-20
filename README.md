# GharStay

A simple, portfolio-ready homestay web app where local families list a private room (with attached bathroom and home-cooked meals) and travellers search, rank by preferences, send booking requests, and leave reviews.

**Stack:** FastAPI + SQLite (`sqlite3`) + plain HTML/CSS/JavaScript (`fetch`).

## How to Run Locally (Windows PowerShell)

```powershell
cd "c:\Users\omish\Downloads\Projects\GharStay"
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open in your browser:
- **App:** `http://127.0.0.1:8000`
- **API Docs (Swagger UI):** `http://127.0.0.1:8000/docs`

On first start, GharStay automatically creates `gharstay.db` and adds sample homestays, bookings, and reviews.

## Demo Accounts

Password for all demo accounts: `password123`

- **Guest:** `priya@gharstay.demo` (has an accepted stay ready to review)
- **Host:** `anita@gharstay.demo` (has listings + a pending request + an overlapping request warning)
- **Host:** `ravi@gharstay.demo`

*(There are also one-click demo login buttons on the Login page!)*

## Run Tests

```powershell
pytest -v
```

## File Guide (for learning & interviews)

- `database.py` — SQLite connection and table definitions (`users`, `sessions`, `listings`, `bookings`, `reviews`)
- `auth.py` — Salted password hashing (`pbkdf2_hmac`) and random session tokens stored in SQLite
- `booking_logic.py` — Date validation, half-open date-overlap formula (`start_a < end_b and end_a > start_b`), and preference ranking score (0–100)
- `seed.py` — Sample homestay data added automatically when the database is empty
- `main.py` — FastAPI API routes + role guards + serves the HTML frontend
- `static/` — Plain HTML, CSS, and JS (`fetch`) pages:
  - `index.html` — Search, filter, and preference ranking
  - `auth.html` — Register / Login + demo buttons
  - `listing.html` — Room details, booked dates, booking request form, and reviews
  - `host.html` — Add/delete rooms and accept/decline bookings (with overlap protection)
  - `bookings.html` — Guest booking status and review form
- `tests/test_booking.py` — `pytest` tests for overlap checks, role guards, bookings, and reviews
