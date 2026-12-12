"""The trading rules and a backtest of them."""
from dataclasses import dataclass


@dataclass
class Rules:
    window: int = 20          # days in the moving average
    target: float = 0.015     # take profit
    hold: int = 20            # sell after this many trading days
    stop: float = 0.0         # optional stop loss, 0 = none
    cost: float = 0.0025      # assumed charges and slippage, both sides


def average(bars, i, window):
    if i + 1 < window:
        return None
    return sum(b["close"] for b in bars[i + 1 - window:i + 1]) / window


def buy_signal(bars, i, rules):
    mean = average(bars, i, rules.window)
    return mean is not None and bars[i]["close"] < mean


def exit_price(bar, entry, days_held, rules):
    """Price and reason if the position closes on this bar, else None."""
    if rules.stop:
        stop = entry * (1 - rules.stop)      # checked first: the worse case
        if bar["low"] <= stop:
            return min(bar["open"], stop), "stop"
    goal = entry * (1 + rules.target)
    if bar["high"] >= goal:
        return max(bar["open"], goal), "target"
    if days_held >= rules.hold:
        return bar["close"], "time"
    return None


def backtest(bars, rules, signal=buy_signal):
    """Signal at one day's close, buy at the next day's open."""
    trades = []
    i = rules.window - 1
    while i < len(bars) - 1:
        if not signal(bars, i, rules):
            i += 1
            continue
        entry = bars[i + 1]["open"]
        for j in range(i + 1, len(bars)):
            result = exit_price(bars[j], entry, j - i, rules)
            if result:
                price, reason = result
                trades.append({"entry_date": bars[i + 1]["date"],
                               "exit_date": bars[j]["date"],
                               "return": price / entry - 1 - rules.cost,
                               "reason": reason})
                break
        else:
            break                             # still open at the end of data
        i = j
    return trades


def summary(trades):
    if not trades:
        return {"trades": 0}
    returns = [t["return"] for t in trades]
    return {"trades": len(returns),
            "win_rate": sum(r > 0 for r in returns) / len(returns),
            "average": sum(returns) / len(returns),
            "worst": min(returns)}
