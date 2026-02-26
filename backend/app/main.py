from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from .db import get_db
from .init_db import init_db
from .models import User, UserSettings, BrokerConnection, Watchlist, WatchlistSymbol, Signal
from .schemas import SignupIn, LoginIn, TokenOut, SettingsOut, SettingsIn, BrokerIn, WatchlistCreate, WatchlistOut, SymbolIn, ScanNowIn, SignalOut
from .security import hash_password, verify_password, create_access_token
from .deps import get_current_user
from .crypto import encrypt
from .worker import scan_user_now

app = FastAPI(title="Signal SaaS v2 (Broker-Validated)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def _startup():
    init_db()

@app.get("/health")
def health():
    return {"ok": True}

# ---- Auth ----
@app.post("/auth/signup", response_model=TokenOut)
def signup(payload: SignupIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(400, "Email already registered")
    u = User(email=payload.email.lower(), password_hash=hash_password(payload.password))
    db.add(u)
    db.commit()
    db.refresh(u)

    # default settings + default watchlist
    s = UserSettings(user_id=u.id)
    wl = Watchlist(user_id=u.id, name="Default")
    db.add_all([s, wl])
    db.commit()

    token = create_access_token(u.email)
    return TokenOut(access_token=token)

@app.post("/auth/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.email == payload.email.lower()).first()
    if not u or not verify_password(payload.password, u.password_hash):
        raise HTTPException(401, "Invalid credentials")
    token = create_access_token(u.email)
    return TokenOut(access_token=token)

# ---- Settings ----
@app.get("/me/settings", response_model=SettingsOut)
def get_settings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if not s:
        raise HTTPException(404, "Settings not found")
    return SettingsOut(
        account_value=s.account_value,
        risk_per_trade_pct=s.risk_per_trade_pct,
        max_position_pct=s.max_position_pct,
        rr_target=s.rr_target,
        timezone=s.timezone,
    )

@app.patch("/me/settings", response_model=SettingsOut)
def patch_settings(payload: SettingsIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if not s:
        s = UserSettings(user_id=user.id)
        db.add(s)
        db.commit()
        db.refresh(s)

    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(s, k, v)
    db.commit()
    db.refresh(s)
    return SettingsOut(
        account_value=s.account_value,
        risk_per_trade_pct=s.risk_per_trade_pct,
        max_position_pct=s.max_position_pct,
        rr_target=s.rr_target,
        timezone=s.timezone,
    )

# ---- Broker connection (user brings own keys) ----
@app.post("/me/broker")
def set_broker(payload: BrokerIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bc = db.query(BrokerConnection).filter(BrokerConnection.user_id == user.id).first()
    if not bc:
        bc = BrokerConnection(user_id=user.id, api_key_enc="", api_secret_enc="")
        db.add(bc)
        db.commit()
        db.refresh(bc)

    bc.env = payload.env
    bc.base_url = payload.base_url
    bc.api_key_enc = encrypt(payload.api_key)
    bc.api_secret_enc = encrypt(payload.api_secret)

    db.commit()
    return {"ok": True}

# ---- Watchlists ----
@app.post("/watchlists", response_model=WatchlistOut)
def create_watchlist(payload: WatchlistCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wl = Watchlist(user_id=user.id, name=payload.name)
    db.add(wl); db.commit(); db.refresh(wl)
    return WatchlistOut(id=wl.id, name=wl.name)

@app.get("/watchlists", response_model=list[WatchlistOut])
def list_watchlists(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wls = db.query(Watchlist).filter(Watchlist.user_id == user.id).all()
    return [WatchlistOut(id=w.id, name=w.name) for w in wls]

@app.post("/watchlists/{watchlist_id}/symbols")
def add_symbol(watchlist_id: int, payload: SymbolIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wl = db.query(Watchlist).filter(Watchlist.id == watchlist_id, Watchlist.user_id == user.id).first()
    if not wl:
        raise HTTPException(404, "watchlist not found")
    sym = payload.symbol.strip().upper()
    existing = db.query(WatchlistSymbol).filter(WatchlistSymbol.watchlist_id == wl.id, WatchlistSymbol.symbol == sym).first()
    if existing:
        return {"ok": True, "already": True}
    s = WatchlistSymbol(watchlist_id=wl.id, symbol=sym, enabled=True)
    db.add(s); db.commit()
    return {"ok": True}

# ---- Scan now (enqueue worker) ----
@app.post("/scan/now")
def scan_now(payload: ScanNowIn, user: User = Depends(get_current_user)):
    # enqueue job
    async_result = scan_user_now.delay(user.id, payload.watchlist_id)
    return {"ok": True, "task_id": async_result.id}

# ---- Signals ----
@app.get("/signals", response_model=list[SignalOut])
def list_signals(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sigs = db.query(Signal).filter(Signal.user_id == user.id).order_by(Signal.id.desc()).limit(200).all()
    out=[]
    for s in sigs:
        out.append(SignalOut(
            id=s.id, market_symbol=s.market_symbol, broker_ticker=s.broker_ticker, strategy=s.strategy,
            entry=s.entry, stop=s.stop, tp1=s.tp1, tp2=s.tp2, rr=s.rr,
            status=s.status, reject_reasons=s.reject_reasons, card_text=s.card_text
        ))
    return out

# ---- Legal/disclaimer ----
@app.get("/disclaimer")
def disclaimer():
    return {
        "disclaimer": "Educational tool only. Not financial advice. Trading involves risk. Past performance is not indicative of future results."
    }
