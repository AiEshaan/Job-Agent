"""
utils.py
--------
Shared utility functions used across the project.
"""

import json
import sqlite3
from config import DB_PATH


def load_profile(user_id: int = 1) -> dict:
    """Load user profile from SQLite database."""
    try:
        conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM user_profiles WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        if not row:
            return {}
        profile = dict(row)
        for field in ("target_roles", "target_locations", "skills", "experience", "education", "projects"):
            if isinstance(profile.get(field), str):
                profile[field] = json.loads(profile[field])
        return profile
    except Exception:
        return {}
