"""cbBTC 1-minute mean-reversion scalper (baseline for validation).

Buys a $100 slice when the close sits more than BUY_BPS below an integer
EMA of the close, sells a $100 slice when it sits more than SELL_BPS above
it. Long only, one open position, deterministic (integer EMA, no clock,
no randomness, no network).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
EMA_N = 6
BUY_BPS = 1
SELL_BPS = 8  # retuned 2026-11-30: EMA6/buy1/sell8 grades +$0.939401, 134 trades (v77 kit)
SLICE = 100_000_000  # $100 in quote units (USDC, 6 decimals)
MAX_SLIP = 100

_ema = None


def on_batch(state, batch):
    global _ema
    if state.warming_up:
        return []
    close = state.close(SYMBOL)
    if close is None:
        return []
    if _ema is None:
        _ema = close
    else:
        # EMA(N): alpha = 2 / (N + 1); integer arithmetic, truncating.
        _ema = (2 * close + (EMA_N - 1) * _ema) // (EMA_N + 1)
    held = state.positions.get(SYMBOL)
    held_qty = held.qty if held else 0
    if close * 10000 < _ema * (10000 - BUY_BPS):
        # Dip: buy one $100 slice.
        if state.cash >= SLICE:
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": SLICE, "max_slippage_bps": MAX_SLIP}]
    elif close * 10000 > _ema * (10000 + SELL_BPS):
        # Rip: sell one $100 slice.
        if held_qty > 0:
            # Ceiling division: the slice must be worth >= $100 at the latest
            # close, else the engine refuses it (below_min_notional).
            qty100 = -(-SLICE * 10 ** 7 // close)
            qty = held_qty if qty100 >= held_qty or qty100 <= 0 else qty100
            if qty == held_qty or state.value(SYMBOL, qty) >= SLICE:
                return [{"side": "sell", "symbol": SYMBOL,
                         "qty": qty, "max_slippage_bps": MAX_SLIP}]
    return []


makefun_bars.run(on_batch)
