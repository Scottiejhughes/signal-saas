from sqlalchemy.orm import Session
from .models import User, Watchlist, WatchlistSymbol, BrokerConnection, Signal
from .crypto import decrypt
from .marketdata import fetch_1h_intraday, resample_to_6h
from .scanner_1h import scan_symbol_1h
from .confirm_6h import confirm_with_6h
from .setup_engine import build_trade, AccountRules, Levels
from .formatter import format_card
from .t212_client import get_instruments
from .t212_mapper import build_maps, best_match_t212_ticker
from .validators import validate_rules, validate_risk, validate_broker

async def run_scan_for_user(db: Session, user: User, watchlist_id: int | None = None, author: str = "") -> dict:
    if not user.settings:
        return {"ok": False, "error": "User settings missing"}
    if not user.broker:
        return {"ok": False, "error": "Broker connection missing"}

    broker: BrokerConnection = user.broker
    api_key = decrypt(broker.api_key_enc)
    api_secret = decrypt(broker.api_secret_enc)

    # Pull instruments per-user (slow but correct). Next step is caching per broker env+account.
    instruments = await get_instruments(broker.base_url, api_key, api_secret)
    maps = build_maps(instruments)

    # choose watchlist
    wl: Watchlist | None = None
    if watchlist_id:
        wl = db.query(Watchlist).filter(Watchlist.id == watchlist_id, Watchlist.user_id == user.id).first()
    if not wl:
        wl = db.query(Watchlist).filter(Watchlist.user_id == user.id).order_by(Watchlist.id.asc()).first()
    if not wl:
        return {"ok": False, "error": "No watchlist"}

    symbols = [s.symbol.upper() for s in wl.symbols if s.enabled]
    if not symbols:
        return {"ok": False, "error": "Watchlist empty"}

    rules = AccountRules(
        account_value=float(user.settings.account_value),
        risk_per_trade_pct=float(user.settings.risk_per_trade_pct),
        max_position_pct=float(user.settings.max_position_pct),
        rr_target=float(user.settings.rr_target),
    )

    approved = []
    rejected = []

    for sym in symbols:
        try:
            df1h = await fetch_1h_intraday(sym)
            candidates = scan_symbol_1h(df1h)
            if not candidates:
                continue
            df6h = resample_to_6h(df1h)

            for c in candidates:
                ok, why = confirm_with_6h(df6h, c)
                if not ok:
                    rejected.append({"symbol": sym, "strategy": c['strategy'], "reasons":[why]})
                    continue

                t212_ticker = best_match_t212_ticker(sym, maps, prefer_type="STOCK")
                if not t212_ticker:
                    rejected.append({"symbol": sym, "strategy": c['strategy'], "reasons":["No T212 match"]})
                    continue

                levels = Levels(
                    resistance=c["levels"]["resistance"],
                    swing_low=c["levels"]["swing_low"],
                    retest_low=c["levels"].get("retest_low"),
                )

                idea = build_trade(
                    ticker=t212_ticker,
                    venue="T212",
                    last_price=c["last_price"],
                    strategy=c["strategy"],
                    levels=levels,
                    rules=rules,
                    expiry="EOD",
                )
                idea["market_symbol"] = sym

                reasons = []
                reasons += validate_rules(idea)
                reasons += await validate_broker(idea, maps, broker.base_url, api_key, api_secret)
                reasons += validate_risk(idea)

                status = "APPROVED" if not reasons else "REJECTED"
                card = format_card(author or user.email, idea)

                sig = Signal(
                    user_id=user.id,
                    market_symbol=sym,
                    broker_ticker=t212_ticker,
                    strategy=c["strategy"],
                    entry=float(idea["entry"]["price"]),
                    stop=float(idea["stop"]["price"]),
                    tp1=float(idea["take_profits"][0]["price"]) if idea["take_profits"] else None,
                    tp2=float(idea["take_profits"][-1]["price"]) if idea["take_profits"] else float("nan"),
                    rr=float(idea["metrics"]["rr_tp2"]),
                    status=status,
                    reject_reasons="; ".join(reasons),
                    card_text=card,
                )
                db.add(sig)
                db.commit()
                db.refresh(sig)

                if status == "APPROVED":
                    approved.append({"id": sig.id, "symbol": sym, "ticker": t212_ticker, "strategy": c["strategy"], "card": card})
                else:
                    rejected.append({"id": sig.id, "symbol": sym, "ticker": t212_ticker, "strategy": c["strategy"], "reasons": reasons})
        except Exception as e:
            rejected.append({"symbol": sym, "strategy": "?", "reasons": [str(e)]})

    return {"ok": True, "approved": approved, "rejected": rejected, "watchlist_id": wl.id}
