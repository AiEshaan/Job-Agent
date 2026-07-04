"""Tests for API endpoints."""
import os
import sqlite3
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api.main import app
from config import DB_PATH
from api.auth import create_token, pwd_context

load_dotenv = __import__("dotenv").load_dotenv
load_dotenv()

client = TestClient(app)

# Ensure tables exist and create a test user for auth
def _setup_test_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # Create users table if missing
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
    # Upsert test user with correct password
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
    return {"id": row["id"], "email": row["email"], "is_verified": row["is_verified"]}


_test_user = _setup_test_db()
_test_token = create_token(_test_user["id"], _test_user["email"])
AUTH_HEADER = {"Authorization": f"Bearer {_test_token}"}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert "AI Job Agent API" in r.json()["message"]


def test_auth_register():
    import uuid
    unique_email = f"new_{uuid.uuid4().hex[:8]}@test.com"
    r = client.post("/auth/register", json={"email": unique_email, "password": "TestPass123"})
    # Single-user: first registration succeeds (200), subsequent ones get 409
    assert r.status_code in (200, 409)


def test_auth_register_duplicate():
    r = client.post("/auth/register", json={"email": "test@test.com", "password": "TestPass123"})
    assert r.status_code == 409


def test_auth_register_weak_password():
    r = client.post("/auth/register", json={"email": "weak@test.com", "password": "weak"})
    assert r.status_code == 400


def test_auth_login():
    r = client.post("/auth/login", json={"email": "test@test.com", "password": "TestPass123"})
    assert r.status_code == 200
    data = r.json()
    assert data["token"] is not None
    assert data["user"]["email"] == "test@test.com"


def test_auth_login_bad_password():
    r = client.post("/auth/login", json={"email": "test@test.com", "password": "wrong"})
    assert r.status_code == 401


def test_auth_me():
    r = client.get("/auth/me", headers=AUTH_HEADER)
    assert r.status_code == 200
    assert "email" in r.json()
    assert r.json()["id"] > 0


def test_auth_check():
    r = client.get("/auth/check")
    assert r.status_code == 200
    assert r.json()["has_users"] is True


def test_settings():
    r = client.get("/settings", headers=AUTH_HEADER)
    assert r.status_code == 200


def test_profile_init():
    r = client.post("/profile/init", headers=AUTH_HEADER)
    assert r.status_code == 200


def test_profile_get():
    r = client.get("/profile", headers=AUTH_HEADER)
    assert r.status_code == 200


def test_contacts_list():
    r = client.get("/contacts", headers=AUTH_HEADER)
    assert r.status_code == 200
    assert "contacts" in r.json()


def test_jobs_list():
    r = client.get("/jobs", headers=AUTH_HEADER)
    assert r.status_code == 200
    assert "jobs" in r.json()


def test_applications_list():
    r = client.get("/applications", headers=AUTH_HEADER)
    assert r.status_code == 200
    assert "applications" in r.json()


def test_stats_dashboard():
    r = client.get("/stats/dashboard", headers=AUTH_HEADER)
    assert r.status_code == 200


def test_email_history():
    r = client.get("/emails/history", headers=AUTH_HEADER)
    assert r.status_code == 200
    assert "emails" in r.json()


def test_agent_runs():
    r = client.get("/agents/runs", headers=AUTH_HEADER)
    assert r.status_code == 200
    assert "runs" in r.json()


def test_contact_not_found():
    r = client.get("/contacts/9999", headers=AUTH_HEADER)
    assert r.status_code == 404


def test_follow_up_status_not_found():
    r = client.get("/agents/follow-up/status/nonexistent", headers=AUTH_HEADER)
    assert r.status_code == 404


def test_auth_required_no_token():
    """Test that endpoints return 401 when REQUIRE_AUTH=true and no token provided."""
    with patch("api.dependencies.REQUIRE_AUTH", True):
        r = client.get("/auth/me")
        assert r.status_code == 401


def test_auth_bypassed_when_disabled():
    """Test that endpoints work without auth when REQUIRE_AUTH=false."""
    with patch("api.dependencies.REQUIRE_AUTH", False):
        r = client.get("/auth/me")
        assert r.status_code == 200


def test_auth_validate_legacy():
    """Legacy validate endpoint returns informational response."""
    r = client.post("/auth/validate?api_key=anything")
    assert r.status_code == 200
    assert r.json()["valid"] is False
