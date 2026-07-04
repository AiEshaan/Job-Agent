#!/usr/bin/env python3
"""
scripts/migrate_sqlite_to_pg.py
-------------------------------
Migrate data from SQLite (agent.db) to PostgreSQL.
Run this after starting PostgreSQL with docker-compose.
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import Any

from config import DB_PATH, DATABASE_URL_SYNC
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker


def get_sqlite_connection():
    """Get SQLite connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_pg_session():
    """Get PostgreSQL session."""
    engine = create_engine(DATABASE_URL_SYNC, echo=False)
    Session = sessionmaker(bind=engine)
    return Session()


def convert_value(val: Any) -> Any:
    """Convert SQLite values to PostgreSQL-compatible values."""
    if val is None:
        return None
    if isinstance(val, (str, int, float, bool)):
        return val
    if isinstance(val, bytes):
        return val.decode('utf-8')
    return str(val)


def migrate_table(session, table_name: str, columns: list[str], sqlite_conn):
    """Migrate a single table from SQLite to PostgreSQL."""
    cursor = sqlite_conn.cursor()
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()

    if not rows:
        print(f"  {table_name}: 0 rows (skipped)")
        return 0

    placeholders = ", ".join([f":{col}" for col in columns])
    cols_str = ", ".join(columns)
    insert_sql = f"INSERT INTO {table_name} ({cols_str}) VALUES ({placeholders}) ON CONFLICT DO NOTHING"

    count = 0
    for row in rows:
        data = {}
        for col in columns:
            data[col] = convert_value(row[col])
        try:
            session.execute(text(insert_sql), data)
            count += 1
        except Exception as e:
            print(f"  ⚠️  Error inserting into {table_name}: {e}")

    session.commit()
    print(f"  {table_name}: {count} rows migrated")
    return count


def main():
    print("=" * 60)
    print("SQLite → PostgreSQL Migration")
    print("=" * 60)

    # Check SQLite exists
    if not DB_PATH.exists():
        print(f"❌ SQLite database not found at {DB_PATH}")
        return

    print(f"📂 Source: {DB_PATH}")
    print(f"🐘 Target: {DATABASE_URL_SYNC}")

    sqlite_conn = get_sqlite_connection()
    pg_session = get_pg_session()

    try:
        # Define table migrations in order (respecting foreign keys)
        migrations = [
            ("contacts", ["id", "name", "email", "company", "title", "source", "created_at", "updated_at"]),
            ("emails_sent", ["id", "contact_id", "subject", "body", "status", "sent_at", "follow_up_count", "last_followup_at"]),
            ("jobs", ["id", "title", "company", "url", "description", "source", "fit_score", "location", "salary_min", "salary_max", "job_type", "remote_type", "found_at", "updated_at"]),
            ("applications", ["id", "job_id", "status", "resume_path", "cover_letter_path", "cover_letter_text", "applied_at", "updated_at", "notes", "ats_score", "interview_date"]),
            ("ats_scores", ["id", "job_id", "resume_version", "score", "missing_keywords", "suggestions", "keyword_match_details", "created_at"]),
            ("cover_letters", ["id", "job_id", "application_id", "content", "version", "model_used", "prompt_version", "generated_at", "is_active"]),
            ("recruiters", ["id", "company", "name", "title", "email", "linkedin_url", "phone", "source", "verified", "created_at", "updated_at"]),
            ("followups", ["id", "application_id", "contact_id", "trigger_type", "days_elapsed", "draft_subject", "draft_body", "status", "sent_at", "created_at"]),
            ("user_profiles", ["id", "user_id", "name", "email", "phone", "location", "linkedin", "github", "target_roles", "target_locations", "summary", "skills", "experience", "education", "projects", "preferences", "created_at", "updated_at"]),
        ]

        total = 0
        for table_name, columns in migrations:
            # Check if table exists in SQLite
            cursor = sqlite_conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
            if not cursor.fetchone():
                print(f"  {table_name}: not in SQLite (skipped)")
                continue

            # Filter columns to only those that exist in SQLite
            cursor.execute(f"PRAGMA table_info({table_name})")
            sqlite_columns = [row[1] for row in cursor.fetchall()]
            valid_columns = [c for c in columns if c in sqlite_columns]

            count = migrate_table(pg_session, table_name, valid_columns, sqlite_conn)
            total += count

        print(f"\n✅ Migration complete: {total} total rows migrated")

    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        pg_session.rollback()
        raise
    finally:
        sqlite_conn.close()
        pg_session.close()


if __name__ == "__main__":
    main()