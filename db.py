"""
db.py
-----
Database connection management with dual support:
- SQLite (legacy CLI compatibility)
- PostgreSQL (FastAPI backend)

Usage:
    # For CLI (uses SQLite by default)
    from db import get_connection
    conn = get_connection()  # Returns sqlite3.Connection

    # For API (uses PostgreSQL)
    from db import get_async_session, get_sync_session
    async with get_async_session() as session:
        ...
"""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from config import (
    DATABASE_URL,
    DATABASE_URL_SYNC,
    DB_PATH,
    DATA_DIR,
)


# Ensure data directory exists
DATA_DIR.mkdir(exist_ok=True)


# ============================================================
# PostgreSQL (Async) - for FastAPI
# ============================================================
_async_engine = None
_async_session_factory = None


def get_async_engine():
    """Get or create the async PostgreSQL engine."""
    global _async_engine
    if _async_engine is None:
        _async_engine = create_async_engine(
            DATABASE_URL,
            echo=os.getenv("SQL_ECHO", "false").lower() == "true",
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
        )
    return _async_engine


def get_async_session_factory():
    """Get or create the async session factory."""
    global _async_session_factory
    if _async_session_factory is None:
        _async_session_factory = async_sessionmaker(
            get_async_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _async_session_factory


async def get_async_session() -> Generator[AsyncSession, None, None]:
    """FastAPI dependency for async database sessions."""
    factory = get_async_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ============================================================
# PostgreSQL (Sync) - for migrations, scripts, LangGraph
# ============================================================
_sync_engine = None
_sync_session_factory = None


def get_sync_engine():
    """Get or create the sync PostgreSQL engine."""
    global _sync_engine
    if _sync_engine is None:
        _sync_engine = create_engine(
            DATABASE_URL_SYNC,
            echo=os.getenv("SQL_ECHO", "false").lower() == "true",
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
        )
    return _sync_engine


def get_sync_session_factory():
    """Get or create the sync session factory."""
    global _sync_session_factory
    if _sync_session_factory is None:
        _sync_session_factory = sessionmaker(
            get_sync_engine(),
            class_=Session,
            expire_on_commit=False,
        )
    return _sync_session_factory


@contextmanager
def get_sync_session() -> Generator[Session, None, None]:
    """Context manager for sync database sessions."""
    factory = get_sync_session_factory()
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# ============================================================
# SQLite (Legacy CLI) - for backward compatibility
# ============================================================
_sqlite_conn: Optional[sqlite3.Connection] = None


def get_sqlite_connection() -> sqlite3.Connection:
    """Get a new SQLite connection each time (safe for callers that close it)."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def close_sqlite_connection():
    """No-op — connections are now per-call."""
    pass


@contextmanager
def get_sqlite_cursor():
    """Context manager for SQLite cursor."""
    conn = get_sqlite_connection()
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


# ============================================================
# Unified Interface (CLI uses this)
# ============================================================
_USE_POSTGRES = os.getenv("USE_POSTGRES", "false").lower() == "true"


def get_connection():
    """
    Get a database connection.
    - CLI: Returns sqlite3.Connection (default)
    - API/Scripts with USE_POSTGRES=true: Returns sqlalchemy Session
    """
    if _USE_POSTGRES:
        # Return a sync session for PostgreSQL
        return get_sync_session_factory()()
    return get_sqlite_connection()


def init_db():
    """Initialize database tables (PostgreSQL via SQLAlchemy)."""
    from models import Base
    engine = get_sync_engine()
    Base.metadata.create_all(engine)
    print("✅ PostgreSQL tables initialized")


def init_sqlite_db():
    """Initialize SQLite database with legacy schema."""
    conn = get_sqlite_connection()
    conn.execute("PRAGMA journal_mode = WAL")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            company TEXT,
            title TEXT,
            source TEXT DEFAULT 'manual',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS emails_sent (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contact_id INTEGER REFERENCES contacts(id) ON DELETE CASCADE,
            subject TEXT NOT NULL,
            body TEXT NOT NULL,
            status TEXT DEFAULT 'sent',
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            follow_up_count INTEGER DEFAULT 0,
            last_followup_at TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            description TEXT,
            source TEXT,
            fit_score REAL DEFAULT 0.0,
            found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER REFERENCES jobs(id) ON DELETE CASCADE,
            status TEXT DEFAULT 'pending',
            resume_path TEXT,
            cover_letter_path TEXT,
            cover_letter_text TEXT,
            ats_score REAL DEFAULT 0.0,
            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            notes TEXT
        )
    """)


    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ats_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER REFERENCES jobs(id) ON DELETE CASCADE,
            resume_version TEXT,
            score REAL NOT NULL,
            missing_keywords TEXT DEFAULT '[]',
            suggestions TEXT DEFAULT '[]',
            keyword_match_details TEXT DEFAULT '{}',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recruiters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            name TEXT,
            title TEXT,
            email TEXT,
            linkedin_url TEXT,
            phone TEXT,
            source TEXT,
            verified INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS followups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id INTEGER REFERENCES applications(id) ON DELETE CASCADE,
            contact_id INTEGER REFERENCES contacts(id) ON DELETE SET NULL,
            trigger_type TEXT,
            days_elapsed INTEGER,
            draft_subject TEXT,
            draft_body TEXT,
            status TEXT DEFAULT 'pending',
            sent_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agent_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT UNIQUE NOT NULL,
            graph_name TEXT NOT NULL,
            status TEXT DEFAULT 'running',
            input_data TEXT DEFAULT '{}',
            output_data TEXT DEFAULT '{}',
            checkpoint_data TEXT,
            error_message TEXT,
            current_node TEXT,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT DEFAULT '',
            email TEXT DEFAULT '',
            phone TEXT DEFAULT '',
            location TEXT DEFAULT '',
            linkedin TEXT DEFAULT '',
            github TEXT DEFAULT '',
            target_roles TEXT DEFAULT '[]',
            target_locations TEXT DEFAULT '[]',
            summary TEXT DEFAULT '',
            skills TEXT DEFAULT '[]',
            experience TEXT DEFAULT '[]',
            education TEXT DEFAULT '[]',
            projects TEXT DEFAULT '[]',
            resume_text TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cover_letters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            job_id INTEGER,
            company TEXT NOT NULL DEFAULT '',
            position TEXT NOT NULL DEFAULT '',
            cover_letter_text TEXT NOT NULL DEFAULT '',
            tone TEXT DEFAULT 'professional',
            version INTEGER DEFAULT 1,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (job_id) REFERENCES jobs(id)
        )
    """)

    cursor.execute("""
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

    conn.commit()

    # Migration: add missing columns to existing tables
    migrations = [
        "ALTER TABLE applications ADD COLUMN cover_letter_text TEXT",
        "ALTER TABLE applications ADD COLUMN ats_score REAL DEFAULT 0.0",
        "ALTER TABLE agent_runs ADD COLUMN error_message TEXT",
        "ALTER TABLE agent_runs ADD COLUMN current_node TEXT",
        "ALTER TABLE user_profiles ADD COLUMN user_id INTEGER",
    ]
    for sql in migrations:
        try:
            cursor.execute(sql)
            conn.commit()
        except sqlite3.OperationalError:
            pass  # Column already exists

    # Create unique index on user_id for user_profiles (ignore if exists)
    try:
        cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_user_profiles_user_id ON user_profiles(user_id)")
        conn.commit()
    except sqlite3.OperationalError:
        pass

    # Performance indexes
    perf_indexes = [
        "CREATE INDEX IF NOT EXISTS idx_jobs_company ON jobs(company)",
        "CREATE INDEX IF NOT EXISTS idx_jobs_fit_score ON jobs(fit_score)",
        "CREATE INDEX IF NOT EXISTS idx_jobs_url ON jobs(url)",
        "CREATE INDEX IF NOT EXISTS idx_applications_job_id ON applications(job_id)",
        "CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status)",
        "CREATE INDEX IF NOT EXISTS idx_emails_sent_contact_id ON emails_sent(contact_id)",
        "CREATE INDEX IF NOT EXISTS idx_contacts_company ON contacts(company)",
        "CREATE INDEX IF NOT EXISTS idx_cover_letters_user_id ON cover_letters(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_agent_runs_status ON agent_runs(status)",
    ]
    for sql in perf_indexes:
        try:
            cursor.execute(sql)
        except sqlite3.OperationalError:
            pass
    conn.commit()

    print("✅ SQLite tables initialized")


# For backward compatibility - CLI scripts use this
def get_db():
    """Alias for get_connection() used by existing CLI code."""
    return get_connection()


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "init-pg":
        init_db()
    elif len(sys.argv) > 1 and sys.argv[1] == "init-sqlite":
        init_sqlite_db()
    else:
        print("Usage: python db.py [init-pg|init-sqlite]")