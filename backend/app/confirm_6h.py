import pandas as pd
from typing import Dict, Any

def confirm_with_6h(df6: pd.DataFrame, candidate: Dict[str, Any]) -> tuple[bool, str]:
    if len(df6) < 20:
        return False, "Not enough 6h data to confirm"
    N=10
    prev6=df6.iloc[:-1]; last6=df6.iloc[-1]
    resistance6 = prev6["high"].tail(N).max()
    if candidate["strategy"] == "BREAKOUT":
        return (bool(last6["close"] >= resistance6), "6h confirms breakout" if last6["close"] >= resistance6 else "6h does not confirm breakout")
    if candidate["strategy"] == "PULLBACK":
        return (bool(last6["close"] >= resistance6), "6h confirms pullback/hold" if last6["close"] >= resistance6 else "6h does not confirm pullback/hold")
    return False, "Unknown strategy"
