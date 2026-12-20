"""
database.py - SQLite database setup and connection helper for GharStay.

We use Python's built-in `sqlite3` module (no ORM) so every SQL query
is visible, simple, and easy to explain in an interview.
"""

import os
import sqlite3
from pathlib import Path

# Default database file lives in the same folder as this script.
# Tests can override this with the GHARSTAY_DB_PATH environment variable.
DEFAULT_DB_PATH = Path(__file__).parent / "gharstay.db"


def get_db_path() -> str:
    """Return the active SQLite database file path."""
    return os.environ.get("GHARSTAY_DB_PATH", str(DEFAULT_DB_PATH))


def get_connection() -> sqlite3.Connection:
    """
    Open a connection to the SQLite database.

    - row_factory = sqlite3.Row lets us read columns by name (e.g. row["city"])
      instead of numbers (e.g. row[2]).
    - PRAGMA foreign_keys = ON makes SQLite enforce links between tables.
    """
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Create all tables if they do not already exist."""
    conn = get_connection()
    try:
        # executescript runs multiple SQL statements at once.
        conn.executescript(
            """
            -- 1. Users table: stores both hosts and guests.
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('host', 'guest')),
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            -- 2. Sessions table: stores login tokens.
            -- When a user logs in, we give them a random token and save it here.
            -- When they log out, we delete the row.
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            -- 3. Listings table: each row is one private homestay room.
            CREATE TABLE IF NOT EXISTS listings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                host_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                city TEXT NOT NULL,
                price_per_night INTEGER NOT NULL CHECK (price_per_night > 0),
                food_type TEXT NOT NULL CHECK (food_type IN ('veg', 'non-veg', 'jain')),
                languages TEXT NOT NULL,
                description TEXT NOT NULL,
                amenities TEXT NOT NULL DEFAULT 'Private room, Attached bathroom, Home-cooked meals',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (host_id) REFERENCES users(id) ON DELETE CASCADE
            );

            -- 4. Bookings table: tracks guest booking requests and host decisions.
            -- Dates are stored as ISO text 'YYYY-MM-DD' so alphabetical order
            -- is the exact same as chronological order!
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                listing_id INTEGER NOT NULL,
                guest_id INTEGER NOT NULL,
                check_in TEXT NOT NULL,
                check_out TEXT NOT NULL,
                guests_count INTEGER NOT NULL DEFAULT 1 CHECK (guests_count >= 1 AND guests_count <= 4),
                total_price INTEGER NOT NULL CHECK (total_price > 0),
                guest_note TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'declined')),
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (listing_id) REFERENCES listings(id) ON DELETE CASCADE,
                FOREIGN KEY (guest_id) REFERENCES users(id) ON DELETE CASCADE
            );

            -- 5. Reviews table: one review per accepted booking.
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_id INTEGER NOT NULL UNIQUE,
                listing_id INTEGER NOT NULL,
                guest_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
                comment TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
                FOREIGN KEY (listing_id) REFERENCES listings(id) ON DELETE CASCADE,
                FOREIGN KEY (guest_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )
        conn.commit()
    finally:
        conn.close()
