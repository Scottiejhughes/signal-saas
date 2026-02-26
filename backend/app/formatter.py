from datetime import datetime, timezone
from typing import Dict, Any

def format_card(author: str, idea: Dict[str, Any], now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    dt = now.strftime("%d %b %Y, %H:%M")

    tkr = idea["ticker"]
    ms = idea.get("market_symbol")
    title = f"{ms} → {tkr}" if ms and ms != tkr else tkr

    entry = idea["entry"]["price"]
    poscap = idea["entry"]["position_cap_pct"]
    stop = idea["stop"]["price"]
    stop_pct = idea["metrics"]["stop_pct"]
    rr = idea["metrics"]["rr_tp2"]
    expiry = idea["order"]["expiry"]

    tp2 = None
    for tp in idea["take_profits"]:
        if tp["label"] in ("TP2","TP"):
            tp2 = tp["price"]
    if tp2 is None:
        tp2 = idea["take_profits"][-1]["price"]
    tp2_pct = idea["metrics"]["tp2_pct"]
    comment = idea.get("comment","")

    return "\n".join([
        author,
        dt,
        f"💡New trade idea: {title}",
        f"⬇️Limit order (Expires {expiry})",
        f"📉Entry: {entry} ({poscap}% max position)",
        f"⛔️Stop Loss: {stop} ({stop_pct:.2f}%)",
        f"✅Take Profit: {tp2} (+{tp2_pct:.2f}%)",
        f"💬Comment: {comment}",
        f"RR 1 : {rr}",
    ])
