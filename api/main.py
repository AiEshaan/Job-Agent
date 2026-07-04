"""
api/main.py
-----------
FastAPI application entry point.
Wraps existing CLI functionality as REST API endpoints.
Run with: uvicorn api.main:app --reload
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from api.auth import router as auth_router
from api.routers.profile import router as profile_router
from api.routers.settings import router as settings_router
from api.routers.contacts import router as contacts_router
from api.routers.emails import router as emails_router
from api.routers.jobs import router as jobs_router
from api.routers.applications import router as applications_router
from api.routers.stats import router as stats_router
from api.routers.agents import router as agents_router

from db import init_sqlite_db
from config import REQUIRE_AUTH
from logging_config import setup_logging, get_logger
import os

logger = get_logger("api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(level=os.getenv("LOG_LEVEL", "INFO"))
    init_sqlite_db()
    
    # Ensure Playwright browser is installed upon deployment
    try:
        import subprocess
        import sys
        logger.info("Checking/Installing Playwright Chromium browser...")
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
        logger.info("Playwright Chromium browser check/installation complete.")
    except Exception as e:
        logger.error(f"Failed to auto-install Playwright Chromium: {e}")
    
    if not REQUIRE_AUTH:
        logger.warning("REQUIRE_AUTH=false: API authentication is DISABLED")
    if not os.getenv("HUNTER_API_KEY"):
        logger.info("No HUNTER_API_KEY configured — email finding/verification disabled")
    
    logger.info("AI Job Agent API started")
    
    yield
    
    logger.info("AI Job Agent API shutting down")


app = FastAPI(
    title="AI Job Agent API",
    description="REST API for the AI Job Agent system - automates job searching, cold emailing, and applications.",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"error": "Rate limit exceeded", "detail": str(exc.detail)},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)},
    )


from slowapi.middleware import SlowAPIMiddleware
app.add_middleware(SlowAPIMiddleware)

cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in cors_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(settings_router)
app.include_router(profile_router)
app.include_router(contacts_router)
app.include_router(emails_router)
app.include_router(jobs_router)
app.include_router(applications_router)
app.include_router(stats_router)
app.include_router(agents_router)


@app.get("/")
def root():
    return {
        "message": "AI Job Agent API",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    import os
    from datetime import datetime, timezone
    import sqlite3
    from config import DB_PATH

    db_ok = False
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' LIMIT 1")
        db_ok = cursor.fetchone() is not None
        conn.close()
    except Exception:
        pass

    config_set = {
        "openrouter_key": bool(os.getenv("OPENROUTER_API_KEY")),
        "gmail": bool(os.getenv("GMAIL_ADDRESS")),
        "hunter": bool(os.getenv("HUNTER_API_KEY")),
    }

    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "database": "sqlite" if db_ok else "not initialized",
        "config": config_set,
    }
