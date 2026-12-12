"""Update prices, build today's watchlist and backtest the rules.

  python main.py                 download from NSE and write watchlist.xlsx
  python main.py --email         also email it
  python main.py --stop 0.05     add a 5% stop loss
"""
import argparse
import csv
import io
from pathlib import Path

from swing import data
from swing.report import send_email, write_excel
from swing.strategy import (Rules, average, backtest, buy_signal, exit_price,
                            summary)

FUNDS = ["NIFTYBEES", "BANKBEES", "JUNIORBEES", "GOLDBEES", "SILVERBEES",
         "EMBASSY", "MINDSPACE", "BIRET", "INDIGRID", "PGINVIT"]


def read_csv(path):
    if not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def nifty50():
    cache = Path("nifty50.csv")
    if not cache.exists():
        cache.write_text(data.fetch(data.NIFTY_URL), encoding="utf-8")
    rows = csv.DictReader(io.StringIO(cache.read_text(encoding="utf-8")))
    return [r["Symbol"].strip() for r in rows]


def debt_status(symbol, debt, limit=0.1):
    if symbol in FUNDS:
        return "fund"
    if symbol not in debt:
        return "not checked"
    return "low debt" if debt[symbol] <= limit else "too much debt"


def watchlist(history, debt, positions, rules):
    held = {p["symbol"].strip().upper(): p for p in positions}
    latest = max(bars[-1]["date"] for bars in history.values())
    rows = []
    for symbol, bars in history.items():
        status = debt_status(symbol, debt)
        if status == "too much debt" and symbol not in held:
            continue
        last, i = bars[-1], len(bars) - 1
        mean = average(bars, i, rules.window)
        action, note = "WAIT", ""
        if symbol in held:
            entry = float(held[symbol]["entry_price"])
            since = [b for b in bars
                     if b["date"].isoformat() >= held[symbol]["entry_date"]]
            days = len(since)
            result = exit_price(last, entry, days, rules)
            action, note = "HOLD", f"day {days} of {rules.hold}"
            if result:
                action, note = "SELL", result[1]
        elif buy_signal(bars, i, rules):
            action = "BUY"
        if last["date"] != latest:
            action, note = "WAIT", "no price for the latest day"
        rows.append({"symbol": symbol, "action": action, "note": note,
                     "date": last["date"].isoformat(), "close": last["close"],
                     "average": round(mean, 2) if mean else None,
                     "debt": status})
    order = {"SELL": 0, "BUY": 1, "HOLD": 2, "WAIT": 3}
    return sorted(rows, key=lambda r: (order[r["action"]], r["symbol"]))


def results(history, debt, rules):
    """The rules, next to buying on any day, to show if the signal helps."""
    rows = []
    for name, signal in (("below average", buy_signal),
                         ("any day", lambda *_: True)):
        trades = [t for s, bars in history.items()
                  if debt_status(s, debt) != "too much debt"
                  for t in backtest(bars, rules, signal)]
        s = summary(trades)
        if s["trades"]:
            rows.append({"entry rule": name, "trades": s["trades"],
                         "win rate %": round(100 * s["win_rate"], 1),
                         "average net %": round(100 * s["average"], 2),
                         "worst %": round(100 * s["worst"], 2)})
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--email", action="store_true")
    p.add_argument("--stop", type=float, default=0.0)
    p.add_argument("--days", type=int, default=365)
    a = p.parse_args()
    rules = Rules(stop=a.stop)

    symbols = nifty50() + FUNDS
    data.update("data", a.days)
    history = data.load("data", symbols)
    if not history:
        raise SystemExit("No price data was loaded.")

    debt = {r["symbol"].strip().upper(): float(r["debt_to_equity"])
            for r in read_csv("fundamentals.csv") if r.get("debt_to_equity")}
    rows = watchlist(history, debt, read_csv("positions.csv"), rules)
    tested = results(history, debt, rules)
    write_excel("watchlist.xlsx", {"Watchlist": rows, "Backtest": tested})

    lines = [f"{r['action']} {r['symbol']} at {r['close']} {r['note']}".strip()
             for r in rows if r["action"] in ("BUY", "SELL")]
    text = "\n".join(lines or ["No buy or sell signals."])
    text += "\n\nBacktest:\n" + "\n".join(str(r) for r in tested)
    print(text)
    if a.email:
        send_email("watchlist.xlsx", text)


if __name__ == "__main__":
    main()
