"""
Lightweight Redis cache helpers.
Used for ideas (24h TTL) and Tavily search results (6h TTL).
"""
import hashlib
import json
from typing import Optional

import structlog
from redis import asyncio as aioredis

from config import get_settings

log = structlog.get_logger()

_redis: Optional[aioredis.Redis] = None


def _get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        settings = get_settings()
        _redis = aioredis.from_url(settings.redis_url, decode_responses=True)
    return _redis


def _key(namespace: str, *parts: str) -> str:
    raw = "|".join(parts).lower().strip()
    digest = hashlib.sha256(raw.encode()).hexdigest()[:16]
    return f"cache:{namespace}:{digest}"


async def cache_get(namespace: str, *parts: str):
    try:
        r = _get_redis()
        raw = await r.get(_key(namespace, *parts))
        if raw:
            log.info("cache.hit", namespace=namespace)
            return json.loads(raw)
    except Exception as e:
        log.warning("cache.get_error", error=str(e))
    return None


async def cache_set(namespace: str, value, ttl: int, *parts: str) -> None:
    try:
        r = _get_redis()
        await r.setex(_key(namespace, *parts), ttl, json.dumps(value))
        log.info("cache.set", namespace=namespace, ttl=ttl)
    except Exception as e:
        log.warning("cache.set_error", error=str(e))
