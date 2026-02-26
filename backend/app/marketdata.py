import os
import httpx
import pandas as pd
from datetime import datetime, timezone
from .md_cache import cache_get, cache_set
from .throttle import AsyncRateLimiter
from .config import ALPHAVANTAGE_KEY

class MarketDataError(RuntimeError):
    pass

AV_LIMITER = AsyncRateLimiter(max_calls=5, period=60)

async def fetch_1h_intraday(symbol: str) -> pd.DataFrame:
    sym = symbol.strip().upper()
    cache_key = f"AV:1H:{sym}"
    cached = await cache_get(cache_key)
    if cached is not None:
        return cached

    if not ALPHAVANTAGE_KEY:
        raise MarketDataError("Missing ALPHAVANTAGE_KEY")

    await AV_LIMITER.acquire()

    url = "https://www.alphavantage.co/query"
    params = {"function":"TIME_SERIES_INTRADAY","symbol":sym,"interval":"60min","outputsize":"compact","apikey":ALPHAVANTAGE_KEY}

    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()

    key = "Time Series (60min)"
    if key not in data:
        raise MarketDataError(f"Unexpected response for {sym}: {data.get('Note') or data.get('Error Message') or 'No candles'}")

    rows = []
    for ts, ohlcv in data[key].items():
        dt = datetime.fromisoformat(ts).replace(tzinfo=timezone.utc)
        rows.append({"dt":dt,"open":float(ohlcv["1. open"]),"high":float(ohlcv["2. high"]),"low":float(ohlcv["3. low"]),"close":float(ohlcv["4. close"]),"volume":float(ohlcv["5. volume"])})
    df = pd.DataFrame(rows).set_index("dt").sort_index()
    await cache_set(cache_key, df)
    return df

def resample_to_6h(df_1h: pd.DataFrame) -> pd.DataFrame:
    ohlc = df_1h[["open","high","low","close"]].resample("6H").agg({"open":"first","high":"max","low":"min","close":"last"})
    vol = df_1h[["volume"]].resample("6H").sum()
    return ohlc.join(vol).dropna()
