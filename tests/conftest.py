"""
tests/conftest.py
-----------------
Shared test fixtures for the AI Job Agent test suite.
"""

import os
import sqlite3
import pytest
from fastapi.testclient import TestClient

os.environ["REQUIRE_AUTH"] = "true"

from api.main import app
from config import DB_PATH
from api.auth import create_token, pwd_context


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


@pytest.fixture(scope="session")
def test_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_verified INTEGER DEFAULT 0,
            verification_token TEXT,
            openrouter_api_key TEXT DEFAULT '',
            gmail_address TEXT DEFAULT '',
            gmail_app_password TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    existing = conn.execute("SELECT id FROM users WHERE email = ?", ("test@test.com",)).fetchone()
    hashed = pwd_context.hash("TestPass123")
    if existing:
        conn.execute("UPDATE users SET password_hash = ? WHERE email = ?", (hashed, "test@test.com"))
    else:
        conn.execute(
            "INSERT INTO users (email, password_hash, is_verified, gmail_address) VALUES (?, ?, ?, ?)",
            ("test@test.com", hashed, 1, "test@test.com"),
        )
    conn.commit()
    row = conn.execute("SELECT id, email, is_verified FROM users WHERE email = ?", ("test@test.com",)).fetchone()
    conn.close()
    yield {"id": row["id"], "email": row["email"], "is_verified": row["is_verified"]}


@pytest.fixture(scope="session")
def auth_token(test_db):
    return create_token(test_db["id"], test_db["email"])


@pytest.fixture(scope="session")
def auth_headers(auth_token):
    return {"Authorization": f"Bearer {auth_token}"}
