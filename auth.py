"""
auth.py - Simple, secure password hashing and session token auth.

We use ONLY Python's standard library (hashlib, hmac, secrets) so there are
no extra binary packages to install on Windows, and every line is transparent:

1. Password hashing:
   We NEVER store plain passwords in the database.
   Instead we add a random "salt" and scramble the password 100,000 times
   with PBKDF2-SHA256. Even two users with the same password get different hashes.

2. Session tokens:
   When you log in, we generate a long random string (`secrets.token_urlsafe`)
   and store it in the `sessions` table linked to your user_id.
   The browser sends that token in the `Authorization: Bearer <token>` header.
"""

import hashlib
import hmac
import secrets
import sqlite3
from typing import Optional

# Number of hashing rounds (higher = slower for attackers to guess passwords).
HASH_ITERATIONS = 100_000


def hash_password(password: str) -> str:
    """Turn a plain-text password into a salted hash string 'salt:hash'."""
    salt = secrets.token_hex(16)  # 32 random hex characters
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        HASH_ITERATIONS,
    )
    return f"{salt}:{derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Check if a plain-text password matches a saved 'salt:hash' string."""
    try:
        salt, expected_hex = stored_hash.split(":", 1)
    except ValueError:
        return False

    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        HASH_ITERATIONS,
    )
    # compare_digest prevents timing attacks (safer than `==` for secrets).
    return hmac.compare_digest(derived.hex(), expected_hex)


def create_session(conn: sqlite3.Connection, user_id: int) -> str:
    """Create a new login token in SQLite and return it."""
    token = secrets.token_urlsafe(32)
    conn.execute(
        "INSERT INTO sessions (token, user_id) VALUES (?, ?)",
        (token, user_id),
    )
    conn.commit()
    return token


def get_user_by_token(conn: sqlite3.Connection, token: str) -> Optional[dict]:
    """Look up the logged-in user for a session token (never returns password_hash)."""
    row = conn.execute(
        """
        SELECT u.id, u.name, u.email, u.role, u.created_at
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token = ?
        """,
        (token,),
    ).fetchone()
    return dict(row) if row else None


def delete_session(conn: sqlite3.Connection, token: str) -> None:
    """Log out by deleting the session token from SQLite."""
    conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    conn.commit()
