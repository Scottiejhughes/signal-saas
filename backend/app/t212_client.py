import base64
import httpx
from typing import Dict, Any, List
from .throttle import AsyncRateLimiter

# Conservative limiter for instruments (docs show low rate)
META_LIMITER = AsyncRateLimiter(max_calls=1, period=50)

def auth_header(api_key: str, api_secret: str) -> Dict[str, str]:
    token = base64.b64encode(f"{api_key}:{api_secret}".encode()).decode()
    return {"Authorization": f"Basic {token}"}

async def get_account_summary(base_url: str, api_key: str, api_secret: str) -> Dict[str, Any]:
    url = f"{base_url.rstrip('/')}/api/v0/equity/account/summary"
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(url, headers=auth_header(api_key, api_secret))
        r.raise_for_status()
        return r.json()

async def get_instruments(base_url: str, api_key: str, api_secret: str) -> List[Dict[str, Any]]:
    await META_LIMITER.acquire()
    url = f"{base_url.rstrip('/')}/api/v0/equity/metadata/instruments"
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.get(url, headers=auth_header(api_key, api_secret))
        r.raise_for_status()
        return r.json()
