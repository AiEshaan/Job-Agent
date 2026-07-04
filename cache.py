"""
cache.py
--------
Redis-based caching layer for rate limiting, job fit scores, and agent state.
Falls back to in-memory dict if Redis is unavailable (development without Docker).
"""

import json
import time
from typing import Any, Optional
from functools import wraps

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

from config import REDIS_URL

# Global Redis connection
_redis_client: Optional[redis.Redis] = None
_fallback_cache: dict = {}


def get_redis() -> Optional[redis.Redis]:
    """Get Redis client, returning None if unavailable."""
    global _redis_client
    if _redis_client is not None:
        return _redis_client

    if not REDIS_AVAILABLE:
        return None

    try:
        _redis_client = redis.from_url(
            REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        _redis_client.ping()
        return _redis_client
    except Exception:
        _redis_client = None
        return None


def cache_get(key: str) -> Optional[Any]:
    """Get a value from cache."""
    r = get_redis()
    if r:
        try:
            val = r.get(key)
            return json.loads(val) if val else None
        except Exception:
            return None
    return _fallback_cache.get(key)


def cache_set(key: str, value: Any, ttl: int = 3600) -> bool:
    """Set a value in cache with TTL in seconds."""
    r = get_redis()
    if r:
        try:
            r.setex(key, ttl, json.dumps(value))
            return True
        except Exception:
            return False
    _fallback_cache[key] = value
    return True


def cache_delete(key: str) -> bool:
    """Delete a value from cache."""
    r = get_redis()
    if r:
        try:
            r.delete(key)
            return True
        except Exception:
            return False
    _fallback_cache.pop(key, None)
    return True


# ============================================================
# Rate Limiting
# ============================================================
def check_rate_limit(model: str, max_per_minute: int = 20) -> bool:
    """Check if a model is within rate limit. Returns True if OK to proceed."""
    r = get_redis()
    key = f"rate_limit:{model}:{int(time.time() // 60)}"

    if r:
        try:
            current = r.incr(key)
            if current == 1:
                r.expire(key, 65)
            return current <= max_per_minute
        except Exception:
            return True  # Fail open
    return True  # No Redis = no rate limiting (dev mode)


def get_rate_limit_remaining(model: str, max_per_minute: int = 20) -> int:
    """Get remaining requests for a model in current minute."""
    r = get_redis()
    key = f"rate_limit:{model}:{int(time.time() // 60)}"

    if r:
        try:
            current = int(r.get(key) or 0)
            return max(0, max_per_minute - current)
        except Exception:
            return max_per_minute
    return max_per_minute


# ============================================================
# Specialized Caches
# ============================================================
def cache_fit_score(job_url: str, profile_hash: str, score: float) -> None:
    """Cache a job fit score for 24 hours."""
    key = f"fit_score:{job_url}:{profile_hash}"
    cache_set(key, score, ttl=86400)


def get_cached_fit_score(job_url: str, profile_hash: str) -> Optional[float]:
    """Get cached fit score if available."""
    key = f"fit_score:{job_url}:{profile_hash}"
    result = cache_get(key)
    return float(result) if result is not None else None


def cache_email_draft(contact_email: str, draft: dict, ttl: int = 3600) -> None:
    """Cache an email draft for 1 hour."""
    key = f"email_draft:{contact_email}"
    cache_set(key, draft, ttl=ttl)


def get_cached_email_draft(contact_email: str) -> Optional[dict]:
    """Get cached email draft if available."""
    key = f"email_draft:{contact_email}"
    return cache_get(key)


if __name__ == "__main__":
    # Quick test
    print(f"Redis available: {get_redis() is not None}")
    cache_set("test_key", {"hello": "world"}, ttl=60)
    print(f"Cache get: {cache_get('test_key')}")
    cache_delete("test_key")
    print(f"After delete: {cache_get('test_key')}")
