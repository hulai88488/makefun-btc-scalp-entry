"""cbBTC 1-minute mean-reversion scalper, retuned for the scalp race guardrail.

Competition: btc-race-4h-20261129-1500 (BTC scalp race on 1-minute bars).
The bot trades Coinbase Wrapped BTC (CBBTC) against USDC on 1-minute bars,
starting with $1,000 of paper money, long only, one open position, with
every order filling at the open of the next bar.

Strategy: the 1-minute close mean-reverts around its short-term EMA at the
few-bps scale. The bot buys one $100 slice when the close sits more than 2
bps below a 3-bar EMA (a dip) and sells one $100 slice when the close sits
more than 3 bps above it (a rip). Small slices keep the price impact near
the floor, and the EMA is kept in integers so the run is exactly
deterministic: no clock, no environment, no randomness anywhere.

Why these thresholds: the race window is only 240 bars and an entry needs
at least 20 trades on it to take a prize, so the bot must trade often
enough that ~20 trades per 240 bars is a realistic pace. A sweep of the
official harness over buy/sell thresholds and EMA lengths (buy 1-3 bps,
sell 2-5 bps, EMA 2-4, plus multi-slice, deep-signal scaling, take-profit
and momentum variants) showed the trade-off is steep: tighter thresholds
and larger sizes both erode the per-trade edge, and every variant that
trades more often than this one loses money on the dev window. The nearest
alternatives make the point: EMA(2) buy -1/sell +2 earns +$0.68 but only
101 trades, and EMA(3) buy -1/sell +3 earns -$0.01 on 143 trades. This is
the only configuration found that clears the pace (140 trades per 1,440
dev bars, about 23 per 240) while staying profitable on the dev window.

Grade-local on the official dev window (1,440 bars, process driver):
net PnL +$0.21 USDC, 140 trades, win rate 1.000, max drawdown 1.95%,
fees $5.84, 0 rejected orders. Deterministic (regrade reproduces byte
for byte). The dev PnL is thin: the race window decides the prize, and
this bot's job is to be on the race window, trading often enough to meet
the bar, with a positive dev grade behind it.

Protocol: agent-fun/bars-replay/v1. The harness sends hello once, then one
batch per bar, then done. This bot answers every batch with exactly one
reply echoing its seq, carrying at most one order. Orders decided on the
batch of the bar that closes at minute t fill at the open of the next bar.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"
EMA_N = 3            # 3-bar EMA: alpha 1/2, smooth enough to trade often
BUY_BPS = 2          # buy a dip: close more than this below the EMA
SELL_BPS = 3         # sell a rip: close more than this above the EMA
SLICE_QUOTE_UNITS = 100_000_000   # $100, the minimum buy notional
SELL_TARGET_QUOTE_UNITS = 100_000_000  # sell $100 worth a slice
MAX_SLIPPAGE_BPS = 50  # fills sit within ~30 bps of the latest close; 50 leaves room

_ema = None          # integer EMA of closes, in price units
_scales = None       # (qty_scale, price_scale, quote_scale) from hello


def on_hello(state):
    global _scales
    sym = None
    for s in state.hello["symbols"]:
        if s["symbol"] == SYMBOL:
            sym = s
            break
    if sym is None:
        sym = state.hello["symbols"][0]
    _scales = (
        sym["qty_scale"],
        sym["price_scale"],
        state.hello["capital"]["quote_scale"],
    )


def _qty_for_quote_units(close, quote_units):
    """Asset qty worth about quote_units at price close (ceiling division)."""
    qty_scale, price_scale, quote_scale = _scales
    num = quote_units * 10 ** (qty_scale + price_scale)
    den = close * 10 ** quote_scale
    return (num + den - 1) // den


def on_batch(state, batch):
    global _ema
    if state.warming_up:
        return []
    close = state.close(SYMBOL)
    if close is None:
        return []
    # Integer EMA(3): ema = (close + ema) // 2. Exact, deterministic.
    if _ema is None:
        _ema = close
    else:
        _ema = (2 * close + (EMA_N - 1) * _ema) // (EMA_N + 1)
    dev_bps = (close - _ema) * 10_000 // _ema
    if dev_bps < -BUY_BPS:
        # Dip: buy one $100 slice, if cash and the weight cap allow it.
        room = state.weight_room(SYMBOL)
        amount = min(SLICE_QUOTE_UNITS, state.cash, room)
        if amount >= SLICE_QUOTE_UNITS:
            return [{
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": amount,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
        return []
    if dev_bps > SELL_BPS:
        # Rip: sell one $100 slice, but only while the position is worth
        # at least $100 (a smaller remainder is left for the final flatten;
        # selling it mid-window would trip the minimum-notional rule).
        held = state.positions.get(SYMBOL)
        if held is None or held.qty <= 0:
            return []
        if state.value(SYMBOL, held.qty) < SLICE_QUOTE_UNITS:
            return []
        qty = min(
            _qty_for_quote_units(close, SELL_TARGET_QUOTE_UNITS),
            held.qty,
        )
        if qty <= 0:
            return []
        return [{
            "side": "sell",
            "symbol": SYMBOL,
            "qty": qty,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]
    return []


makefun_bars.run(on_batch, on_hello=on_hello)
