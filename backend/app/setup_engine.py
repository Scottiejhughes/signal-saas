from dataclasses import dataclass
from typing import Literal, Optional, Dict, Any
from datetime import datetime, timezone
import uuid

Strategy = Literal["BREAKOUT","PULLBACK"]

@dataclass
class AccountRules:
    account_value: float
    risk_per_trade_pct: float = 0.005
    max_position_pct: float = 0.15
    rr_target: float = 2.0
    tp1_enable: bool = True
    tp1_r_multiple: float = 1.0
    tp1_size_pct: float = 50.0
    max_stop_pct: float = 0.20
    price_buffer_pct: float = 0.0025
    retest_band_pct: float = 0.0030

@dataclass
class Levels:
    resistance: float
    swing_low: float
    retest_low: Optional[float] = None

def _pct(a: float, b: float) -> float:
    return (b-a)/a if a else 0.0

def build_trade(ticker: str, venue: str, last_price: float, strategy: Strategy, levels: Levels, rules: AccountRules, expiry: str="EOD") -> Dict[str, Any]:
    if strategy=="BREAKOUT":
        entry = levels.resistance*(1+rules.price_buffer_pct)
        stop = levels.swing_low*(1-rules.price_buffer_pct)
    elif strategy=="PULLBACK":
        entry_center = levels.resistance
        band = levels.resistance*rules.retest_band_pct
        entry = min(max(last_price, entry_center-band), entry_center+band)
        if levels.retest_low is None:
            raise ValueError("PULLBACK requires retest_low.")
        stop = levels.retest_low*(1-rules.price_buffer_pct)
    else:
        raise ValueError("Unknown strategy")
    if stop>=entry: raise ValueError("Invalid: stop must be below entry")
    stop_dist = abs(_pct(entry, stop))
    if stop_dist>rules.max_stop_pct:
        raise ValueError(f"Invalid: stop distance {stop_dist:.2%} exceeds max {rules.max_stop_pct:.2%}")

    risk_budget = rules.account_value*rules.risk_per_trade_pct
    risk_per_share = entry-stop
    shares_risk = risk_budget/risk_per_share
    max_position_value = rules.account_value*rules.max_position_pct
    shares_cap = max_position_value/entry
    shares = min(shares_risk, shares_cap)
    position_value = shares*entry

    tp2 = entry + risk_per_share*rules.rr_target
    rr_tp2 = (tp2-entry)/(entry-stop)

    tps=[]
    if rules.tp1_enable:
        tp1 = entry + risk_per_share*rules.tp1_r_multiple
        tps=[{"label":"TP1","price":round(tp1,4),"size_pct":rules.tp1_size_pct},
             {"label":"TP2","price":round(tp2,4),"size_pct":round(100.0-rules.tp1_size_pct,2)}]
        comment="intial target of +1R for 50% of position; after TP1 move stop to breakeven"
    else:
        tps=[{"label":"TP","price":round(tp2,4),"size_pct":100.0}]
        comment="single RR-based target"

    return {
        "id": uuid.uuid4().hex,
        "created_at": datetime.now(timezone.utc),
        "ticker": ticker,
        "venue": venue,
        "strategy": strategy,
        "order": {"type":"LIMIT","expiry":expiry},
        "entry": {"price":round(entry,4), "position_cap_pct": round(rules.max_position_pct*100,2)},
        "stop": {"price":round(stop,4)},
        "take_profits": tps,
        "sizing": {"risk_budget": round(risk_budget,2), "shares": round(shares,6), "position_value": round(position_value,2)},
        "metrics": {"stop_pct": round(_pct(entry, stop)*100,2), "tp2_pct": round(_pct(entry,tp2)*100,2), "rr_tp2": round(rr_tp2,2)},
        "comment": comment,
        "validation": {"rules":"PENDING","broker":"PENDING","risk":"PENDING"},
        "status":"SUGGESTED",
        "reject_reasons": [],
        "market_symbol": None,
    }
