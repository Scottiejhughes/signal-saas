import pandas as pd
from typing import List, Dict, Any

def scan_breakout_1h(df: pd.DataFrame) -> Dict[str, Any] | None:
    if len(df) < 40: return None
    N = 20
    prev = df.iloc[:-1]; last = df.iloc[-1]
    resistance = prev["high"].tail(N).max()
    swing_low = prev["low"].tail(N).min()
    if last["close"] > resistance:
        return {"strategy":"BREAKOUT","levels":{"resistance":float(resistance),"swing_low":float(swing_low)},"last_price":float(last["close"])}
    return None

def scan_pullback_1h(df: pd.DataFrame) -> Dict[str, Any] | None:
    if len(df) < 60: return None
    N = 20; M = 12
    prev = df.iloc[:-1]; last = df.iloc[-1]
    resistance = prev["high"].tail(N).max()
    recent = df.iloc[-(M+1):-1]
    if not (recent["close"] > resistance).any(): return None
    band = resistance * 0.003
    near = abs(last["close"] - resistance) <= band
    holds = last["close"] >= resistance
    if near and holds:
        retest_low = float(df.iloc[-6:]["low"].min())
        swing_low = float(prev["low"].tail(N).min())
        return {"strategy":"PULLBACK","levels":{"resistance":float(resistance),"swing_low":float(swing_low),"retest_low":float(retest_low)},"last_price":float(last["close"])}
    return None

def scan_symbol_1h(df: pd.DataFrame) -> List[Dict[str, Any]]:
    out=[]
    b=scan_breakout_1h(df); 
    if b: out.append(b)
    p=scan_pullback_1h(df); 
    if p: out.append(p)
    return out
