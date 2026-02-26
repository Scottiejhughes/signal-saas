from typing import Optional, Dict, Any

def build_maps(instruments: list[dict]) -> Dict[str, Any]:
    by_ticker={}
    by_symbol_guess={}
    for inst in instruments:
        t=inst.get("ticker")
        if t:
            by_ticker[str(t)] = inst
            if "_" in str(t):
                sym=str(t).split("_",1)[0].upper()
                by_symbol_guess.setdefault(sym, inst)
    return {"by_ticker": by_ticker, "by_symbol_guess": by_symbol_guess}

def best_match_t212_ticker(market_symbol: str, maps: Dict[str, Any], prefer_type: str="STOCK") -> Optional[str]:
    s = market_symbol.strip().upper()
    by_ticker = maps.get("by_ticker", {})
    by_symbol_guess = maps.get("by_symbol_guess", {})

    if s in by_ticker:
        return s

    guess = by_symbol_guess.get(s)
    if guess:
        if guess.get("type") == prefer_type:
            return guess.get("ticker")
        return guess.get("ticker")

    candidates=[]
    for t, inst in by_ticker.items():
        if isinstance(t,str) and t.startswith(s+"_"):
            candidates.append(inst)
    if not candidates:
        return None
    typed=[c for c in candidates if c.get("type")==prefer_type]
    pick = typed[0] if typed else candidates[0]
    return pick.get("ticker")
