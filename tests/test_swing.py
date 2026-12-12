import datetime as dt
import unittest

from main import watchlist
from swing.data import parse, trim
from swing.strategy import Rules, backtest, exit_price

RULES = Rules(window=3, target=0.02, hold=3, cost=0.0)


def bars(closes):
    return [{"date": dt.date(2026, 1, 1) + dt.timedelta(i), "open": c,
             "high": c, "low": c, "close": c} for i, c in enumerate(closes)]


class Tests(unittest.TestCase):
    def test_parse_handles_nse_spacing(self):
        text = ("SYMBOL, SERIES, DATE1, OPEN_PRICE, HIGH_PRICE, LOW_PRICE, "
                "CLOSE_PRICE\nGOLDBEES, EQ, 29-Nov-2024, 1, 2, 0.5, 1.5\n"
                "BOND, GS, 29-Nov-2024, 1, 1, 1, 1\n")
        [(symbol, bar)] = list(parse(text))
        self.assertEqual((symbol, bar["close"]), ("GOLDBEES", 1.5))

    def test_split_drops_old_history(self):
        self.assertEqual(len(trim(bars([100, 101, 50, 51]))), 2)

    def test_buys_next_day_and_takes_profit(self):
        [trade] = backtest(bars([100, 100, 90, 91, 95]), RULES)
        self.assertEqual(trade["reason"], "target")
        self.assertEqual(trade["entry_date"], dt.date(2026, 1, 4))

    def test_time_exit(self):
        [trade] = backtest(bars([100, 100, 90, 90, 90, 90]), RULES)
        self.assertEqual(trade["reason"], "time")

    def test_stop_wins_when_both_are_touched(self):
        bar = {"open": 100, "high": 103, "low": 90, "close": 100}
        rules = Rules(target=0.02, stop=0.05)
        self.assertEqual(exit_price(bar, 100, 1, rules), (95, "stop"))

    def test_indebted_stock_is_left_out(self):
        history = {"AAA": bars([100, 100, 90]), "BBB": bars([100, 100, 90])}
        rows = watchlist(history, {"AAA": 2.0}, [], RULES)
        self.assertEqual([(r["symbol"], r["action"], r["debt"]) for r in rows],
                         [("BBB", "BUY", "not checked")])


if __name__ == "__main__":
    unittest.main()
