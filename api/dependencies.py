"""
api/dependencies.py
-------------------
Shared FastAPI dependencies: DB sessions, JWT auth.
"""

from typing import Generator, Optional
import sqlite3
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlite3 import Connection as SQLiteConnection

from db import get_connection
from config import DB_PATH, REQUIRE_AUTH

security = HTTPBearer(auto_error=False)


def get_db() -> Generator[SQLiteConnection, None, None]:
    """Get a fresh SQLite connection per request (thread-safe for FastAPI)."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()


def verify_auth(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
):
    """
    JWT-based auth.  Bearer token = JWT from /auth/login.
    If REQUIRE_AUTH=false, auth is bypassed (dev mode).
    """
    if not REQUIRE_AUTH:
        _attach_dev_user(request)
        return True

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header. Log in first.",
        )

    from api.auth import decode_token

    payload = decode_token(credentials.credentials)

    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT id, email, is_verified FROM users WHERE id = ?",
            (int(payload["sub"]),),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        raise HTTPException(status_code=401, detail="User not found")

    request.state.user = dict(row)
    return True


def _attach_dev_user(request: Request):
    """Attach a dev-mode user when REQUIRE_AUTH=false."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        try:
            row = conn.execute("SELECT id, email, is_verified FROM users LIMIT 1").fetchone()
        except sqlite3.OperationalError:
            row = None
        if row:
            request.state.user = dict(row)
        else:
            request.state.user = {"id": 0, "email": "dev@localhost", "is_verified": 1}
    finally:
        conn.close()
