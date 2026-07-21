"""Simple file-based TTL cache to avoid hammering Yahoo Finance on every request."""
import json
import time
from pathlib import Path
from typing import Any, Callable, Optional

CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _cache_path(key: str) -> Path:
    safe_key = key.replace("/", "_")
    return CACHE_DIR / f"{safe_key}.json"


def get_or_fetch(key: str, ttl_seconds: int, fetch_fn: Callable[[], Any]) -> Any:
    """Return cached value if fresh, else call fetch_fn, cache result, and return it."""
    path = _cache_path(key)
    if path.exists():
        try:
            payload = json.loads(path.read_text())
            if time.time() - payload["cached_at"] < ttl_seconds:
                return payload["value"]
        except (json.JSONDecodeError, KeyError):
            pass  # fall through to refetch

    value = fetch_fn()
    path.write_text(json.dumps({"cached_at": time.time(), "value": value}))
    return value


def peek(key: str) -> Optional[Any]:
    """Return cached value regardless of TTL, or None. Used as a stale fallback on fetch errors."""
    path = _cache_path(key)
    if path.exists():
        try:
            return json.loads(path.read_text())["value"]
        except (json.JSONDecodeError, KeyError):
            return None
    return None
