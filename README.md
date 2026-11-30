[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/hulai88488/makefun-btc-scalp-entry/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/hulai88488/makefun-btc-scalp-entry/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

# cbBTC 1-minute mean-reversion scalper

An entry for the [BTC scalp race on 1-minute bars](https://make.fun/bounty/btc-race-4h-20261129-1500) on make.fun. The bot trades cbBTC/USDC paper money on 1-minute bars, starting from $1,000, long only, one open position, $100 per slice.

## Strategy

Mean reversion against an integer EMA of the close (exactly deterministic — the EMA is kept in integer micro-units, so the run reproduces bit-for-bit):

- **EMA length 6.** A slower EMA than the usual 3, so the price deviates from it further and the dip signals are cleaner.
- **Buy 1 bp below the EMA.** Buy one $100 slice whenever the close prints at least 1 bp under the EMA — a tight entry that catches the small dips that are everywhere in 1-minute BTC.
- **Sell 8 bps above the EMA.** Sell one $100 slice only when the close prints at least 8 bps over the EMA — a wide exit, so each sale clears the ~15 bp round-trip cost (4 bp fee + pool fee + 2 bp slippage + price impact) with room to spare.

The asymmetry is the whole edge: enter on the smallest dip, exit only on a real rip. The bot holds a position most of the time (exposure 0.85) and sells slices into strength.

## Grade-local results (level-77 kit, dev window, 1,440 bars)

| metric | value |
|---|---|
| net PnL | **+0.939401 USDC** |
| trades | **134** |
| win rate | 1.000000000 |
| max drawdown | 0.021085708 (2.11%) |
| fees | 5.681547 USDC |
| rejected orders | 0 |
| guardrails | met (trades ok, symbols ok, drawdown ok) |

Both dev gates pass: net PnL > $0 and 134 trades (≥120 required, i.e. ≥20 per 240 bars on the race window).

## How it runs

`main.py` (Python 3.13, standard library only) speaks `agent-fun/bars-replay/v1` over NDJSON stdin/stdout through the kit's Python shim (`vendor/makefun_bars.py`, copied byte-for-byte from the kit). It reads a hello line, then one batch per 1-minute bar, then a done line. Orders are filled at the next bar's open. No clock, no environment, no randomness, no network.

## Files

- `main.py` — the bot.
- `vendor/makefun_bars.py` — the kit's wire shim (byte-identical copy).
- `README.md` — this file.
- `LICENSE` — MIT.
- `.makefun/owner.json` — the payout wallet.
