from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List

class SignupIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

class SettingsOut(BaseModel):
    account_value: float
    risk_per_trade_pct: float
    max_position_pct: float
    rr_target: float
    timezone: str

class SettingsIn(BaseModel):
    account_value: Optional[float] = None
    risk_per_trade_pct: Optional[float] = None
    max_position_pct: Optional[float] = None
    rr_target: Optional[float] = None
    timezone: Optional[str] = None

class BrokerIn(BaseModel):
    env: str = "demo"
    base_url: str = "https://demo.trading212.com"
    api_key: str
    api_secret: str

class WatchlistCreate(BaseModel):
    name: str = "Default"

class WatchlistOut(BaseModel):
    id: int
    name: str

class SymbolIn(BaseModel):
    symbol: str

class ScanNowIn(BaseModel):
    watchlist_id: int
    prefer_type: str = "STOCK"

class SignalOut(BaseModel):
    id: int
    market_symbol: str
    broker_ticker: str
    strategy: str
    entry: float
    stop: float
    tp1: Optional[float]
    tp2: float
    rr: float
    status: str
    reject_reasons: str
    card_text: str
