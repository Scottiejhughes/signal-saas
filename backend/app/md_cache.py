import asyncio
from cachetools import TTLCache
from typing import Any

_candles_cache = TTLCache(maxsize=1024, ttl=600)
_lock = asyncio.Lock()

async def cache_get(key: str) -> Any:
    async with _lock:
        return _candles_cache.get(key)

async def cache_set(key: str, value: Any) -> None:
    async with _lock:
        _candles_cache[key] = value
