from sqlalchemy import String, Integer, Float, Boolean, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from .db import Base

def utcnow():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    settings = relationship("UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan")
    broker = relationship("BrokerConnection", back_populates="user", uselist=False, cascade="all, delete-orphan")
    watchlists = relationship("Watchlist", back_populates="user", cascade="all, delete-orphan")
    signals = relationship("Signal", back_populates="user", cascade="all, delete-orphan")

class UserSettings(Base):
    __tablename__ = "user_settings"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    account_value: Mapped[float] = mapped_column(Float, default=10000.0)
    risk_per_trade_pct: Mapped[float] = mapped_column(Float, default=0.005)
    max_position_pct: Mapped[float] = mapped_column(Float, default=0.15)
    rr_target: Mapped[float] = mapped_column(Float, default=2.0)
    timezone: Mapped[str] = mapped_column(String(64), default="Europe/London")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="settings")

class BrokerConnection(Base):
    __tablename__ = "broker_connections"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    broker: Mapped[str] = mapped_column(String(32), default="t212")
    env: Mapped[str] = mapped_column(String(16), default="demo")  # demo/live
    base_url: Mapped[str] = mapped_column(String(255), default="https://demo.trading212.com")
    api_key_enc: Mapped[str] = mapped_column(Text)
    api_secret_enc: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="broker")

class Watchlist(Base):
    __tablename__ = "watchlists"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(120), default="Default")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="watchlists")
    symbols = relationship("WatchlistSymbol", back_populates="watchlist", cascade="all, delete-orphan")

class WatchlistSymbol(Base):
    __tablename__ = "watchlist_symbols"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    watchlist_id: Mapped[int] = mapped_column(ForeignKey("watchlists.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(32))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    watchlist = relationship("Watchlist", back_populates="symbols")
    __table_args__ = (UniqueConstraint("watchlist_id","symbol", name="uq_watchlist_symbol"),)

class Signal(Base):
    __tablename__ = "signals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    market_symbol: Mapped[str] = mapped_column(String(32))
    broker_ticker: Mapped[str] = mapped_column(String(64))
    strategy: Mapped[str] = mapped_column(String(16))

    entry: Mapped[float] = mapped_column(Float)
    stop: Mapped[float] = mapped_column(Float)
    tp1: Mapped[float | None] = mapped_column(Float, nullable=True)
    tp2: Mapped[float] = mapped_column(Float)

    rr: Mapped[float] = mapped_column(Float)
    score: Mapped[float] = mapped_column(Float, default=0.0)

    status: Mapped[str] = mapped_column(String(16), default="APPROVED")  # APPROVED/REJECTED
    reject_reasons: Mapped[str] = mapped_column(Text, default="")

    card_text: Mapped[str] = mapped_column(Text, default="")

    user = relationship("User", back_populates="signals")
