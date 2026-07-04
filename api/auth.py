"""
api/auth.py
-----------
User registration, login, and email verification.
Single-user: registration is open only once.
"""

import os
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from jose import jwt, JWTError

from config import DB_PATH, JWT_SECRET, JWT_ALGORITHM, JWT_EXPIRY_HOURS, DATA_DIR
from api.dependencies import verify_auth

router = APIRouter(prefix="/auth", tags=["auth"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _get_jwt_secret() -> str:
    """Get JWT secret: from env, or generate and persist to file."""
    global JWT_SECRET
    if JWT_SECRET and JWT_SECRET != "changeme-generate-a-real-secret-with-secrets-token_urlsafe-64":
        return JWT_SECRET
    secret_file = DATA_DIR / ".jwt_secret"
    if secret_file.exists():
        return secret_file.read_text().strip()
    new_secret = secrets.token_urlsafe(64)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    secret_file.write_text(new_secret)
    return new_secret


_jwt_secret = None


def _ensure_jwt_secret() -> str:
    global _jwt_secret
    if _jwt_secret is None:
        _jwt_secret = _get_jwt_secret()
    return _jwt_secret


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str

    def validate_password(self):
        if len(self.password) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not any(c.isupper() for c in self.password):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in self.password):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in self.password):
            raise ValueError("Password must contain at least one digit")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    message: str
    token: str | None = None
    user: dict | None = None


def create_token(user_id: int, email: str) -> str:
    secret = _ensure_jwt_secret()
    payload = {
        "sub": str(user_id),
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRY_HOURS),
    }
    return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    secret = _ensure_jwt_secret()
    try:
        return jwt.decode(token, secret, algorithms=[JWT_ALGORITHM])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )


@router.post("/register", response_model=AuthResponse)
def register(body: RegisterRequest):
    try:
        body.validate_password()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    conn = _get_db()
    try:
        row = conn.execute("SELECT id FROM users LIMIT 1").fetchone()
        if row:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user already exists. This is a single-user app.",
            )

        hashed = pwd_context.hash(body.password)

        cursor = conn.execute(
            "INSERT INTO users (email, password_hash, is_verified, gmail_address) VALUES (?, ?, ?, ?)",
            (body.email, hashed, 1, body.email),
        )
        conn.commit()
        user_id = cursor.lastrowid

        jwt_token = create_token(user_id, body.email)
        return AuthResponse(
            message="Registration successful.",
            token=jwt_token,
            user={"email": body.email},
        )
    finally:
        conn.close()


@router.get("/verify/{token}", response_class=HTMLResponse)
def verify_email(token: str):
    conn = _get_db()
    try:
        row = conn.execute(
            "SELECT id, email FROM users WHERE verification_token = ?", (token,)
        ).fetchone()
        if not row:
            return HTMLResponse(
                "<h2>Invalid or expired verification link.</h2><p><a href='/login'>Go to Login</a></p>",
                status_code=400,
            )

        conn.execute(
            "UPDATE users SET is_verified = 1, verification_token = NULL WHERE id = ?",
            (row["id"],),
        )
        conn.commit()

        return HTMLResponse(
            "<h2>Email verified!</h2>"
            "<p>You can now <a href='/login'>log in</a>.</p>"
            "<script>setTimeout(() => window.location.href = '/login', 2000);</script>"
        )
    finally:
        conn.close()


@router.post("/login", response_model=AuthResponse)
def login(body: LoginRequest):
    conn = _get_db()
    try:
        row = conn.execute(
            "SELECT id, email, password_hash, is_verified FROM users WHERE email = ?",
            (body.email,),
        ).fetchone()

        if not row or not pwd_context.verify(body.password, row["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        if not row["is_verified"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email not verified. Check your inbox.",
            )

        token = create_token(row["id"], row["email"])
        return AuthResponse(
            message="Login successful",
            token=token,
            user={"id": row["id"], "email": row["email"]},
        )
    finally:
        conn.close()


@router.get("/me")
def get_me(request: Request, _auth=Depends(verify_auth)):
    user = getattr(request.state, "user", None)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return {"id": user["id"], "email": user["email"], "is_verified": user["is_verified"]}


@router.get("/check")
def check_auth():
    conn = _get_db()
    try:
        row = conn.execute("SELECT id FROM users LIMIT 1").fetchone()
        return {
            "registered": row is not None,
            "has_users": row is not None,
        }
    finally:
        conn.close()


@router.post("/validate")
def validate_key(api_key: str):
    return {"valid": False, "message": "Legacy endpoint. Use /auth/login instead."}


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

    def validate_new_password(self):
        if len(self.new_password) < 8:
            raise ValueError("New password must be at least 8 characters")
        if not any(c.isupper() for c in self.new_password):
            raise ValueError("New password must contain at least one uppercase letter")
        if not any(c.islower() for c in self.new_password):
            raise ValueError("New password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in self.new_password):
            raise ValueError("New password must contain at least one digit")


@router.post("/change-password")
def change_password(request: Request, body: ChangePasswordRequest, _auth=Depends(verify_auth)):
    user = getattr(request.state, "user", None)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        body.validate_new_password()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    conn = _get_db()
    try:
        row = conn.execute("SELECT id, password_hash FROM users WHERE id = ?", (user["id"],)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="User not found")

        if not pwd_context.verify(body.current_password, row["password_hash"]):
            raise HTTPException(status_code=400, detail="Current password is incorrect")

        new_hash = pwd_context.hash(body.new_password)
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user["id"]))
        conn.commit()

        return {"message": "Password changed successfully"}
    finally:
        conn.close()
