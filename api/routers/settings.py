"""
api/routers/settings.py
-----------------------
Per-user settings stored in the users table (not .env).
"""

import sqlite3
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from api.dependencies import verify_auth
from config import DB_PATH

router = APIRouter(prefix="/settings", tags=["settings"])

SECRET_KEYS = {"openrouter_api_key", "gmail_app_password"}


def _get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _mask(key: str, value: str) -> str:
    if key in SECRET_KEYS and value and len(value) > 10:
        return value[:6] + "..." + value[-4:]
    return value or ""


def _get_user_settings(user_id: int) -> dict:
    conn = _get_db()
    try:
        row = conn.execute(
            "SELECT openrouter_api_key, gmail_address, gmail_app_password FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            return {}
        return {
            "openrouter_api_key": row["openrouter_api_key"] or "",
            "gmail_address": row["gmail_address"] or "",
            "gmail_app_password": row["gmail_app_password"] or "",
        }
    finally:
        conn.close()


def get_user_api_key(user_id: int) -> str | None:
    settings = _get_user_settings(user_id)
    key = settings.get("openrouter_api_key", "")
    return key if key else None


def get_user_smtp(user_id: int) -> tuple[str, str]:
    settings = _get_user_settings(user_id)
    return settings.get("gmail_address", ""), settings.get("gmail_app_password", "")


class SettingsUpdate(BaseModel):
    settings: dict


@router.get("")
def get_settings(request: Request, _auth=Depends(verify_auth)):
    user = request.state.user
    settings = _get_user_settings(user["id"])
    response_map = {"openrouter_api_key": "OPENROUTER_API_KEY", "gmail_address": "GMAIL_ADDRESS", "gmail_app_password": "GMAIL_APP_PASSWORD"}
    masked = {response_map.get(k, k): _mask(k, v) for k, v in settings.items()}
    return {"settings": masked}


@router.put("")
def update_settings(request: Request, body: SettingsUpdate, _auth=Depends(verify_auth)):
    user = request.state.user
    allowed = {"openrouter_api_key", "gmail_address", "gmail_app_password", "OPENROUTER_API_KEY", "GMAIL_ADDRESS", "GMAIL_APP_PASSWORD"}
    key_map = {"OPENROUTER_API_KEY": "openrouter_api_key", "GMAIL_ADDRESS": "gmail_address", "GMAIL_APP_PASSWORD": "gmail_app_password"}
    updates = {}
    for k, v in body.settings.items():
        db_key = key_map.get(k, k)
        if db_key in {"openrouter_api_key", "gmail_address", "gmail_app_password"} and v:
            updates[db_key] = v
    if not updates:
        raise HTTPException(status_code=400, detail="No valid settings to update")

    conn = _get_db()
    try:
        set_clauses = []
        values = []
        for k, v in updates.items():
            if v:  # Only update non-empty values
                set_clauses.append(f"{k} = ?")
                values.append(v)
        if set_clauses:
            values.append(user["id"])
            conn.execute(
                f"UPDATE users SET {', '.join(set_clauses)} WHERE id = ?",
                values,
            )
            conn.commit()
    finally:
        conn.close()

    settings = _get_user_settings(user["id"])
    response_map = {"openrouter_api_key": "OPENROUTER_API_KEY", "gmail_address": "GMAIL_ADDRESS", "gmail_app_password": "GMAIL_APP_PASSWORD"}
    masked = {response_map.get(k, k): _mask(k, v) for k, v in settings.items()}
    return {"message": "Settings saved", "settings": masked}
