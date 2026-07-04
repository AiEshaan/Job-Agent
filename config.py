"""
config.py
---------
Loads settings from your .env file so no secrets are hardcoded in scripts.
Every other script in this project imports from here.
"""

import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

# Find the project root (the folder this file lives in) and load .env from there
PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")

# --- API keys / secrets ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
HUNTER_API_KEY = os.getenv("HUNTER_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# --- LLM Provider Settings ---
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openrouter")  # "anthropic" or "openrouter"
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

# --- Database ---
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://jobagent:jobagent@localhost:5432/jobagent")
DATABASE_URL_SYNC = os.getenv("DATABASE_URL_SYNC", "postgresql://jobagent:jobagent@localhost:5432/jobagent")

# --- Redis ---
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# --- Paths ---
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"
DB_PATH = DATA_DIR / "agent.db"  # Legacy SQLite for CLI compatibility
PROFILE_PATH = DATA_DIR / "profile.json"

# --- Model settings ---
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-3-5-sonnet-20241022")

# Primary model — openai/gpt-oss-120b handles structured output, reasoning, and coding well.
# Fallback: google/gemma-4-31b-it for when gpt-oss is rate-limited.
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-oss-120b:free")
OPENROUTER_MODEL_FALLBACK = os.getenv("OPENROUTER_MODEL_FALLBACK", "google/gemma-4-31b-it:free")

# Model routing — specialized free models for each role
MODEL_CHAINS = {
    "coding": ["qwen/qwen3-coder:free", "google/gemma-4-31b-it:free"],
    "reasoning": ["qwen/qwen3-next-80b-a3b-instruct:free", "google/gemma-4-31b-it:free"],
    "resume": ["openai/gpt-oss-120b:free", "meta-llama/llama-3.3-70b-instruct:free"],
    "email": ["openai/gpt-oss-120b:free", "google/gemma-4-31b-it:free"],
    "chat": ["google/gemma-4-31b-it:free", "openai/gpt-oss-120b:free"],
    "vision": ["nvidia/nemotron-nano-12b-v2-vl:free"],
}

# --- Rate limiting (per model, requests per minute) ---
RATE_LIMITS = {
    "openai/gpt-oss-120b:free": 20,
    "google/gemma-4-31b-it:free": 20,
    "qwen/qwen3-coder:free": 20,
    "qwen/qwen3-next-80b-a3b-instruct:free": 20,
    "meta-llama/llama-3.3-70b-instruct:free": 20,
    "nvidia/nemotron-nano-12b-v2-vl:free": 20,
}

# --- LLM Retry Settings ---
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "5"))
LLM_INITIAL_BACKOFF = int(os.getenv("LLM_INITIAL_BACKOFF", "2"))
LLM_TIMEOUT_CONNECT = int(os.getenv("LLM_TIMEOUT_CONNECT", "10"))
LLM_TIMEOUT_READ = int(os.getenv("LLM_TIMEOUT_READ", "180"))

# --- SMTP Settings ---
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_TIMEOUT = int(os.getenv("SMTP_TIMEOUT", "30"))

# --- Upload Limits ---
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
RESUME_TRUNCATE_CHARS = int(os.getenv("RESUME_TRUNCATE_CHARS", "10000"))

# --- Auto-Apply ---
AUTO_APPLY_DRY_RUN = os.getenv("AUTO_APPLY_DRY_RUN", "false").lower() in ("true", "1", "yes")

# --- Safety check on import ---
REQUIRE_AUTH = os.getenv("REQUIRE_AUTH", "true").lower() in ("true", "1", "yes")

# --- JWT ---
JWT_SECRET = os.getenv("JWT_SECRET", secrets.token_urlsafe(64))
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_HOURS = 24 * 7  # 7 days

def check_config():
    """Run this at the start of any script to catch missing setup early."""
    missing = []

    provider = LLM_PROVIDER.lower() if LLM_PROVIDER else "openrouter"
    if provider == "openrouter":
        if not OPENROUTER_API_KEY:
            missing.append("OPENROUTER_API_KEY")
    else:
        if not ANTHROPIC_API_KEY:
            missing.append("ANTHROPIC_API_KEY")

    if missing:
        print("⚠️  Missing required settings in your .env file:")
        for m in missing:
            print(f"   - {m}")
        print("   Copy .env.example to .env and fill these in.")
        raise SystemExit(1)