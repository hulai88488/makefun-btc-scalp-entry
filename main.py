"""cbBTC 1-minute mean-reversion scalper for make.fun's BTC scalp race.

Trades CBBTC/USDC on 1-minute bars, starting with $1,000 of paper money,
long only, one open position. Strategy: the 1-minute close mean-reverts
around its 3-bar EMA at the few-bps scale. Buy a $100 slice when the close
sits more than 2 bps below the EMA (a dip); sell a $100 slice when the
close sits more than 3 bps above it (a rip). One slice per bar, at most.

The EMA is kept in integers (alpha 1/2, the exact EMA(3) weight), so the
run is exactly deterministic: no clock, no environment, no randomness,
no network. The kit's Python shim owns the wire (agent-fun/bars-replay/v1).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
# $100 in quote units (quote_scale 6): the minimum trade size.
SLICE_QUOTE_UNITS = 100_000_000
# Cash buffer kept above the slice so the 4 bps fee never starves a buy.
BUY_CASH_BUFFER = 500_000
BUY_BPS = 2
SELL_BPS = 3
MAX_SLIPPAGE_BPS = 100

# The integer EMA(3) of the close, in the close's own integer units.
_ema = None


def _slice_qty(state):
    """Quantity of CBBTC worth one $100 slice at the latest close.

    Ceiling so the slice is worth at least $100 at the latest close,
    capped at what is held (selling the remainder empties the position,
    which the rules allow below the minimum notional).
    """
    price = state.close(SYMBOL)
    held = state.positions.get(SYMBOL)
    if price is None or held is None or held.qty <= 0:
        return 0
    s = state.symbols[SYMBOL]
    quote_scale = state.hello["capital"]["quote_scale"]
    # value = qty * price * 10**quote_scale // 10**(qty_scale + price_scale)
    div = 10 ** (s["qty_scale"] + s["price_scale"] - quote_scale)
    qty = (SLICE_QUOTE_UNITS * div + price - 1) // price
    return min(qty, held.qty)


def on_batch(state, batch):
    global _ema
    # Only act on a fresh bar for the symbol; a missing bar leaves the
    # close stale and there is nothing new to trade on.
    fresh = any(b.get("symbol") == SYMBOL for b in batch.get("bars", []))
    close = state.close(SYMBOL)
    if close is None:
        return []
    if fresh:
        _ema = close if _ema is None else (_ema + close) // 2
    if _ema is None or state.warming_up or not fresh:
        return []
    # Buy the dip: close more than BUY_BPS below the EMA. All comparisons
    # are integer (close - ema) * 10000 against BUY_BPS * ema, so no float
    # ever enters the decision. If cash cannot cover a slice, fall through:
    # the sell test below cannot fire on a dip bar anyway.
    if (close - _ema) * 10_000 < -BUY_BPS * _ema:
        if state.cash >= SLICE_QUOTE_UNITS + BUY_CASH_BUFFER:
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": SLICE_QUOTE_UNITS,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    # Sell the rip: close more than SELL_BPS above the EMA.
    if (close - _ema) * 10_000 > SELL_BPS * _ema:
        qty = _slice_qty(state)
        if qty <= 0:
            return []
        return [{"side": "sell", "symbol": SYMBOL, "qty": qty,
                 "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    return []


makefun_bars.run(on_batch)
