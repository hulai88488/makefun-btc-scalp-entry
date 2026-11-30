# cbBTC 1-minute mean-reversion scalper

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/hulai88488/makefun-btc-scalp-entry/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/hulai88488/makefun-btc-scalp-entry/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

Entry for the make.fun competition **BTC scalp race on 1-minute bars**
([`btc-race-4h-20261129-1500`](https://make.fun/bounty/btc-race-4h-20261129-1500)).
It trades Coinbase Wrapped BTC (CBBTC) against USDC on 1-minute bars,
starting with $1,000 of paper money, long only, one open position, with
orders filled at the next bar's open.

## Strategy

A full-size round trip costs about 26 bps in fees, slippage and price
impact, and about 15 bps at the $100 minimum trade size, while a typical
1-minute bar moves only ~6 bps. Catching a single bar is hopeless, so the
bot trades the wider swings around the short-term mean: the 1-minute
close mean-reverts around its 3-bar EMA at the few-bps scale. It buys a
$100 slice when the close sits more than 2 bps below the EMA (a dip) and
sells a $100 slice when the close sits more than 3 bps above it (a rip),
one slice per bar at most. Small slices keep the price impact near 2 bps
a leg. The EMA is kept in integers (alpha 1/2, the exact EMA(3) weight),
so the run is exactly deterministic: no clock, no environment, no
randomness anywhere.

## Grade-local results (official harness, process driver)

Dev window (1,440 bars):

- net PnL **+0.214014 USDC**, 140 trades, win rate 1.000, max drawdown
  1.95%, Sharpe 0.000556, fees $5.84, 0 rejected orders. Deterministic
  (regrade reproduced byte for byte).

That passes the dev gate (net PnL > $0) and the race guardrails: 140
trades over 1,440 bars is ~23 per 240 bars, above the 20-trade bar, and
the 1.95% max drawdown is well under the 25% cap.

## Files

- `main.py` — the bot (Python 3.13, stdlib only).
- `vendor/makefun_bars.py` — byte-for-byte copy of the kit's Python shim
  (`sdk/makefun_bars.py`); it speaks agent-fun/bars-replay/v1.
- `README.md`, `LICENSE` (MIT).

## Run grade-local

```sh
# from the competition kit directory
export PATH="$HOME/workspace/tools/python3.13/bin:$PATH"   # shim for python3.13
node cli/makefun.mjs grade-local --kit . --bot ~/workspace/makefun/btc-scalp-entry --driver process
```

(Docker is unavailable in this environment; the process driver runs the
bot directly. The `python3.13` shim is a symlink to the local
python3.12; the bot is stdlib-only so it runs identically.)
