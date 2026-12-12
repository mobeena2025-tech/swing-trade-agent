# Swing-trade alert agent (NSE)

Screens Nifty 50 shares, ETFs, REITs and InvITs from NSE's daily price files and writes a watchlist of buy and sell signals to Excel, with optional email.

## Rules

* **Buy:** close is below the 20-day average. The backtest buys at the next day's open.
* **Sell:** 1.5% profit, or after 20 trading days. A stop loss is optional (`--stop 0.05`).
* **Debt filter:** shares with debt-to-equity above 0.1 are left out. Fill in `fundamentals.csv` yourself; anything missing is marked "not checked".

## Run it

```bash
pip install -r requirements.txt
python -m unittest
python main.py            # first run downloads a year of prices
```

To track what you hold, copy `positions.example.csv` to `positions.csv` and add rows with dates as `YYYY-MM-DD`.

For email, set `SMTP\_USER` and `SMTP\_APP\_PASSWORD` (a Gmail app password) as environment variables, then run `python main.py --email`. Never put the password in the code.

## Backtest

The `Backtest` sheet compares the buy rule with buying on any day, using the same exits and 0.25% assumed costs. If the two look alike, the rule is adding nothing.

## \## Results



One year of NSE data, run on 12 December 2026:



| Entry rule | Trades | Win rate | Average net | Worst |

|---|---|---|---|---|

| Below 20-day average | 1015 | 81.2% | -0.26% | -25.63% |

| Any day | 1850 | 82.3% | -0.16% | -26.63% |



The rule did not beat buying on any day, and both lost money on average. A high win rate hid large losses.

## Limits

* A high win rate is expected with a small target and no stop loss. Check the average and worst trade too.
* Uses today's Nifty 50 members, which flatters past results.
* Splits and bonuses are only detected as jumps above 30%; dividends are ignored.
* A learning project, not investment advice. It places no orders.

