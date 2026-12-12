"""Download and load NSE's daily "full bhavcopy" price files."""
import csv
import datetime as dt
import io
import urllib.error
import urllib.request
from pathlib import Path

ARCHIVE = "https://nsearchives.nseindia.com"
DAY_URL = ARCHIVE + "/products/content/sec_bhavdata_full_{:%d%m%Y}.csv"
NIFTY_URL = ARCHIVE + "/content/indices/ind_nifty50list.csv"
SERIES = {"EQ", "RR", "IV"}            # shares and ETFs, REITs, InvITs


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8-sig")


def update(folder, days=365, today=None):
    """Download any missing days. Holidays return 404 and are skipped."""
    folder = Path(folder)
    folder.mkdir(exist_ok=True)
    today = today or dt.date.today()
    failures = 0
    for back in range(days, -1, -1):
        day = today - dt.timedelta(back)
        path = folder / f"{day:%Y-%m-%d}.csv"
        if day.weekday() > 4 or path.exists():   # special weekend sessions are skipped
            continue
        try:
            path.write_text(fetch(DAY_URL.format(day)), encoding="utf-8")
            failures = 0
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
        except (urllib.error.URLError, TimeoutError) as error:
            failures += 1
            if failures == 5:
                raise SystemExit(f"Cannot reach NSE: {error}")


def parse(text):
    """Yield (symbol, bar) for each tradable row of one day's file."""
    for row in csv.DictReader(io.StringIO(text), skipinitialspace=True):
        row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
        if row.get("SERIES") not in SERIES:
            continue
        try:
            yield row["SYMBOL"], {
                "date": dt.datetime.strptime(row["DATE1"], "%d-%b-%Y").date(),
                "open": float(row["OPEN_PRICE"]),
                "high": float(row["HIGH_PRICE"]),
                "low": float(row["LOW_PRICE"]),
                "close": float(row["CLOSE_PRICE"]),
            }
        except (KeyError, ValueError):
            continue


def load(folder, symbols):
    """Return {symbol: [bars, oldest first]}."""
    history = {s: {} for s in symbols}
    for path in sorted(Path(folder).glob("*.csv")):
        for symbol, bar in parse(path.read_text(encoding="utf-8")):
            if symbol in history:
                history[symbol][bar["date"]] = bar
    return {s: trim([days[d] for d in sorted(days)])
            for s, days in history.items() if days}


def trim(bars, jump=0.3):
    """Drop history before a price jump that looks like a split or bonus."""
    start = 0
    for i in range(1, len(bars)):
        if abs(bars[i]["open"] / bars[i - 1]["close"] - 1) > jump:
            start = i
    return bars[start:]
