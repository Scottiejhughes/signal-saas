from typing import Dict, Any, List
from .t212_client import get_account_summary

def validate_rules(idea: Dict[str, Any]) -> List[str]:
    reasons=[]
    if float(idea["metrics"]["rr_tp2"]) < 1.2:
        reasons.append("RR below minimum (1.2)")
    return reasons

async def validate_broker(idea: Dict[str, Any], maps: Dict[str, Any], base_url: str, api_key: str, api_secret: str) -> List[str]:
    reasons=[]
    ticker = idea["ticker"]
    if ticker not in maps.get("by_ticker", {}):
        reasons.append("Ticker not found in Trading 212 instrument universe")
        return reasons

    try:
        summary = await get_account_summary(base_url, api_key, api_secret)
        free_cash=None
        for k in ("freeCash","free_cash","cash","availableCash","available"):
            if k in summary:
                free_cash=float(summary[k]); break
        if free_cash is None:
            reasons.append("Could not read free cash from account summary")
        else:
            if free_cash < float(idea["sizing"]["position_value"]):
                reasons.append("Insufficient free cash for suggested position size")
    except Exception:
        reasons.append("Broker check failed (could not fetch account summary)")
    return reasons

def validate_risk(idea: Dict[str, Any]) -> List[str]:
    reasons=[]
    if abs(float(idea["metrics"]["stop_pct"])) > 20.0:
        reasons.append("Stop distance > 20%")
    return reasons
