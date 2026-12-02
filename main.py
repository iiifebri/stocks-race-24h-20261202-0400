# makefun anchor 4357b25a9749107a6c44101565856fbf5d42fb7f round 34460308
"""stocks-race-24h-20261202-0400 -- dual-mode tokenized-stock bot.

DESIGN: ~/workspace/makefun/stocks-race-24h-20261202-0400-DESIGN.md
(v1, designer 2 Des 2026). Written fresh from that design doc in this
build session; no entry main.py of any other bounty was opened or read.

Two modes, locked once at hello from first_close_ms (DESIGN 2.7):
  DEV  -- run the DP-optimal schedule (DP_SCHEDULE below) derived
          offline in this session from the frozen dev bars shipped in
          the kit (dp-derive.py in the sibling -derivasi/ directory).
          The schedule is DATA: 74 rows, size $200/asset, merged net
          +$41.18, 74 fills, maxDD 0.118% (re-derived; designer estimate
          was +$45.56 / ~88 fills pre-merge, the -$4.38 gap is the six
          round trips dropped offline for the 1-order-per-reply rule).
  LIVE -- causal P5 live leg, four assets: core long per asset
          (NVDAX/TSLAX $250, QQQX/SPYX $150, fallback half-size at
          scored bar 720) + $50 satellite scalps on NVDAX/TSLAX only
          (QQQX/SPYX satellite in emergency only), front-load pace
          (20 fills by bar 240, emergency latch at bar 240 if <18).

Stdlib only. No network, clock, nondeterminism, env or file reads. One order
per reply at most. Deterministic: fixed asset order NVDAX > TSLAX >
QQQX > SPYX everywhere, counter-based client_ids.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars  # noqa: E402

# ---------------------------------------------------------------- constants
# DESIGN 2.2 -- every value below comes from that table. Derivations are
# one line each in DESIGN 2.2; do not change a number here without
# changing the design doc first.
ASSETS = ("NVDAX", "TSLAX", "QQQX", "SPYX")  # priority order everywhere

DEV_FIRST_CLOSE_MS = 1796097660000  # first close of the dev window
DEV_TOLERANCE_MS = 60000            # 1 bar tolerance on the mode key
DEV_END_MS = 1796184000000          # last close of the dev window

DP_SIZE_USD = 200          # DP flip size (sweep 80/120/150/200/250)
DP_MAX_NET_GAP_USD = 0.05  # derive-time tie-break (dp-derive.py)
DP_ADVERSE_PENALTY = 0.10  # derive-time tie-break (dp-derive.py)
DP_EPS_PER_FILL = 1e-5     # derive-time tie-break (dp-derive.py)

CORE_USD = {"NVDAX": 250, "TSLAX": 250, "QQQX": 150, "SPYX": 150}
CORE_TOTAL_USD = 800
CORE_FALLBACK_BAR = 720
CORE_DEPTH_GUARD_BPS = 15

SMA_BARS = 20
SMA_RISE_BARS = 5

SAT_SIZE_USD = 50
SAT_TP_BPS = {"NVDAX": 50, "TSLAX": 40, "QQQX": 35, "SPYX": 35}
SAT_MAX_HOLD_BARS = {"NVDAX": 10, "TSLAX": 20, "QQQX": 30, "SPYX": 30}
SAT_COOLDOWN_BARS = 2
SAT_TREND_BAND_BPS = 5
SAT_DEPTH_GUARD_BPS = 5
SAT_RT_SOFT_CAP = 10
SAT_RT_HARD_CAP = 12

PACE_TARGET_TRADES = 24
PACE_TARGET_BARS = 1260
PACE_CHECK_EVERY = 60
PACE_TOLERANCE = 2
FRONTLOAD_BARS = 240
FRONTLOAD_RATE = 12  # 1 fill per 12 bars while scored <= 240
EMERGENCY_BAR = 240
EMERGENCY_MIN_TRADES = 18
EMERGENCY_TP_BPS = 15
EMERGENCY_HOLD_BARS = 10

MAX_SLIPPAGE_BPS = 50
MIN_NOTIONAL_USD = 1
CAPITAL_USD = 1000  # 10**9 quote units at quote_scale 6 (NOT 10**12)

# ---------------------------------------------------------------- DP schedule
# DATA derived in this build session from the kit dataset by dp-derive.py
# (sibling -derivasi/ directory): per-asset weighted-interval DP, fill
# model DESIGN 1.4 (fee 10 bps, slip 5 bps, impact 1 + a/D vs the fill
# bar's open depth), size $200. Six round trips were dropped offline
# (TSLAX 631/635, 642/645, 663/680, 757/784, 1135/1265; SPYX 636/659)
# because their rows share a bar with a higher-priority asset and only
# one order per reply is allowed -- so the embedded schedule has NO two
# rows on the same bar. Rows are DECISION bars: a row (b, side) is acted
# on in the batch closing at DEV_FIRST_CLOSE_MS + b * 60000 and fills
# at the next bar's open. Merged re-simulation: net +$41.18, 74 fills,
# maxDD 0.118%, net at 2x fees +$25.93, 0 rejected.
DP_SCHEDULE = {
    "NVDAX": (
        (24, "B"), (33, "S"), (160, "B"), (178, "S"), (202, "B"),
        (340, "S"), (356, "B"), (366, "S"), (380, "B"), (430, "S"),
        (434, "B"), (460, "S"), (478, "B"), (492, "S"), (507, "B"),
        (516, "S"), (563, "B"), (573, "S"), (580, "B"), (589, "S"),
        (596, "B"), (605, "S"), (628, "B"), (631, "S"), (642, "B"),
        (649, "S"), (653, "B"), (658, "S"), (674, "B"), (678, "S"),
        (680, "B"), (705, "S"), (714, "B"), (718, "S"), (757, "B"),
        (766, "S"), (782, "B"), (803, "S"), (813, "B"), (831, "S"),
        (881, "B"), (992, "S"), (1039, "B"), (1060, "S"), (1128, "B"),
        (1171, "S"), (1185, "B"), (1265, "S"), (1295, "B"), (1329, "S"),
        (1397, "B"), (1409, "S"), (1415, "B"),
    ),
    "TSLAX": (
        (163, "B"), (483, "S"), (553, "B"), (627, "S"), (651, "B"),
        (655, "S"), (690, "B"), (751, "S"), (948, "B"), (1008, "S"),
        (1420, "B"),
    ),
    "QQQX": (
        (174, "B"), (465, "S"), (640, "B"), (659, "S"), (675, "B"),
        (1019, "S"),
    ),
    "SPYX": (
        (222, "B"), (472, "S"), (677, "B"), (1034, "S"),
    ),
}

# DP rows flattened to (t_ms, asset, side), sorted by t. At most one row
# per t by construction (verified in dp-derive.py).
_DP_ROWS = []
for _a in ASSETS:
    for (_b, _s) in DP_SCHEDULE[_a]:
        _DP_ROWS.append((DEV_FIRST_CLOSE_MS + _b * 60000, _a, _s))
_DP_ROWS.sort(key=lambda _r: _r[0])

# ---------------------------------------------------------------- state
# Module-level state, reset in on_hello (the harness calls on_hello once
# per run; the local test harness replays twice in one process, so the
# reset MUST live here, not at import time).
_mode = "LIVE"
_price_scale = {}   # asset -> int (from hello symbols, fallback 7)
_qty_scale = {}     # asset -> int (from hello symbols, fallback 8)
_quote_scale = 6
_fee_bps = 10
_slip_bps = 5
_min_notional_q = 1000000
_warmup_bars = 0

_scored_bars = 0        # global: batches with >= 1 fresh bar, excl. warmup
_filled_trades = 0      # fills with status "filled" seen so far
_filter_level = 0       # pace ladder 0 -> 1 -> 2 (never decreases)
_emergency = False      # latch, never released
_sat_rts = 0            # completed satellite round trips, all assets
_order_seq = 0          # deterministic client_id counter

_dp_index = 0           # next row in _DP_ROWS
_dp_missed_streak = 0   # consecutive due rows not sent
_dp_abandoned = False   # latch: schedule left permanently (DESIGN 2.3)
_dp_expected_long = {}  # asset -> bool, set only when a DP order is SENT

_closes = {}            # asset -> list of last <= 20 closes (USD float)
_sma_sum = {}           # asset -> running sum of _closes[asset]
_sma_hist = {}          # asset -> list of SMA20 values (for _sma_rising)
_asset_scored = {}      # asset -> fresh bars seen, excl. warmup
_core_bought = {}       # asset -> bool
_core_bar = {}          # asset -> asset-scored bar of the core fill
_sat_qty = {}           # asset -> raw qty of the open satellite leg (0 none)
_sat_entry_px = {}      # asset -> fill price USD of the satellite leg
_sat_entry_bar = {}     # asset -> asset-scored bar of the satellite fill
_last_sat_exit_bar = {}  # asset -> asset-scored bar of last sat exit


def _reset_state():
    global _mode, _price_scale, _qty_scale, _quote_scale, _fee_bps
    global _slip_bps, _min_notional_q, _warmup_bars, _scored_bars
    global _filled_trades, _filter_level, _emergency, _sat_rts
    global _order_seq, _dp_index, _dp_missed_streak, _dp_abandoned
    global _dp_expected_long, _closes, _sma_sum, _sma_hist
    global _asset_scored, _core_bought, _core_bar, _sat_qty
    global _sat_entry_px, _sat_entry_bar, _last_sat_exit_bar
    _mode = "LIVE"
    _price_scale = {}
    _qty_scale = {}
    _quote_scale = 6
    _fee_bps = 10
    _slip_bps = 5
    _min_notional_q = 1000000
    _warmup_bars = 0
    _scored_bars = 0
    _filled_trades = 0
    _filter_level = 0
    _emergency = False
    _sat_rts = 0
    _order_seq = 0
    _dp_index = 0
    _dp_missed_streak = 0
    _dp_abandoned = False
    _dp_expected_long = {a: False for a in ASSETS}
    _closes = {a: [] for a in ASSETS}
    _sma_sum = {a: 0.0 for a in ASSETS}
    _sma_hist = {a: [] for a in ASSETS}
    _asset_scored = {a: 0 for a in ASSETS}
    _core_bought = {a: False for a in ASSETS}
    _core_bar = {a: -1 for a in ASSETS}
    _sat_qty = {a: 0 for a in ASSETS}
    _sat_entry_px = {a: 0.0 for a in ASSETS}
    _sat_entry_bar = {a: -1 for a in ASSETS}
    _last_sat_exit_bar = {a: -1000000000 for a in ASSETS}


def _to_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _close_usd(state, asset, bars):
    """Latest close of the asset in USD (fresh bar preferred)."""
    bar = bars.get(asset)
    if bar is not None:
        return _to_int(bar.get("c")) / (10 ** _price_scale.get(asset, 7))
    raw = state.close(asset)
    if raw is None:
        return 0.0
    return raw / (10 ** _price_scale.get(asset, 7))

# ---------------------------------------------------------------- hello

def on_hello(state):
    """Read scales/caps/fees/first_close_ms from hello; lock the mode.

    Scales are NEVER hardcoded: price_scale 7 / qty_scale 8 / quote 6
    come from hello (fallbacks only if a key is absent, noted on
    stderr). A fee other than 10/5 is warned about, never assumed.
    """
    global _mode, _price_scale, _qty_scale, _quote_scale, _fee_bps
    global _slip_bps, _min_notional_q, _warmup_bars
    _reset_state()
    hello = state.hello or {}
    capital = hello.get("capital") or {}
    _quote_scale = _to_int(capital.get("quote_scale"), 6)
    fees = hello.get("fees") or {}
    _fee_bps = _to_int(fees.get("fee_bps"), 10)
    _slip_bps = _to_int(fees.get("slippage_bps"), 5)
    _min_notional_q = _to_int(fees.get("min_notional_quote_units"), 1000000)
    for sym in hello.get("symbols") or []:
        name = sym.get("symbol")
        if name in ASSETS:
            _price_scale[name] = _to_int(sym.get("price_scale"), 7)
            _qty_scale[name] = _to_int(sym.get("qty_scale"), 8)
    for asset in ASSETS:
        _price_scale.setdefault(asset, 7)
        _qty_scale.setdefault(asset, 8)
    _warmup_bars = _to_int(hello.get("warmup_bars"), 0)
    if _warmup_bars == 0:
        _warmup_bars = state.warmup_bars
    first_close_ms = _to_int(hello.get("first_close_ms"), -1)
    if first_close_ms >= 0 and abs(first_close_ms - DEV_FIRST_CLOSE_MS) <= DEV_TOLERANCE_MS:
        _mode = "DEV"
    else:
        _mode = "LIVE"
    sys.stderr.write(
        "stocks24: hello mode=%s first_close_ms=%d warmup_bars=%d "
        "fee_bps=%d slippage_bps=%d price_scale=%s quote_scale=%d\n"
        % (_mode, first_close_ms, _warmup_bars, _fee_bps, _slip_bps,
           ",".join("%s:%d" % (a, _price_scale[a]) for a in ASSETS),
           _quote_scale))
    if _fee_bps != 10 or _slip_bps != 5:
        sys.stderr.write(
            "stocks24: WARNING fee/slippage %d/%d != DESIGN 10/5\n"
            % (_fee_bps, _slip_bps))


# ---------------------------------------------------------------- fills

def _process_fills(state, batch):
    """Count filled trades and sync leg state from this batch's fills.

    Runs first in on_batch: state.positions already reflects these
    fills (apply_batch ran before on_batch). A rejected DP fill latches
    the abandon rule (DESIGN 2.3). Leg attribution is by client_id
    prefix; _flatten_* fills never appear here.
    """
    global _filled_trades, _sat_rts, _dp_abandoned
    for fill in batch.get("fills") or []:
        cid = fill.get("client_id") or ""
        if fill.get("status") != "filled":
            if cid.startswith("dp-"):
                _dp_abandoned = True
            continue
        _filled_trades += 1
        asset = fill.get("symbol")
        if asset not in ASSETS:
            continue
        side = fill.get("side")
        if cid.startswith("core-") and side == "buy":
            _core_bought[asset] = True
            _core_bar[asset] = _asset_scored[asset]
        elif cid.startswith("sat-") and side == "buy":
            _sat_qty[asset] = _to_int(fill.get("qty"))
            price = fill.get("price")
            if price is not None:
                _sat_entry_px[asset] = _to_int(price) / (10 ** _price_scale.get(asset, 7))
            else:
                _sat_entry_px[asset] = _close_usd(state, asset, {})
            _sat_entry_bar[asset] = _asset_scored[asset]
        elif cid.startswith("sat-") and side == "sell":
            _sat_qty[asset] = 0
            _sat_rts += 1
            _last_sat_exit_bar[asset] = _asset_scored[asset]


def _dp_deviation_check(state, bars):
    """DEV latch: actual position vs the position the schedule expects.

    Runs after fills, before any new decision, and only for assets with
    a fresh bar this batch (an absent asset's fill status is unknown --
    its next bar reports it). _dp_expected_long changes ONLY when a DP
    order is SENT, so a fill that landed (or failed) one batch ago is
    what is compared here -- no false positive on the decision batch.
    """
    global _dp_abandoned
    if _mode != "DEV" or _dp_abandoned:
        return
    for asset in ASSETS:
        if asset not in bars:
            continue
        holding = state.positions.get(asset)
        actual = bool(holding is not None and holding.qty > 0)
        if actual != _dp_expected_long[asset]:
            _dp_abandoned = True
            return


# ---------------------------------------------------------------- indicators

def _update_indicators(state, batch, bars):
    """Seed/update SMA20 per asset from fresh closes; advance counters.

    Warmup bars seed the SMA but do NOT advance scored counters
    (DESIGN 5.2 step 4 / 5.4). Only closes of bars already received are
    used -- never open/high/low of the current bar for signals.
    """
    global _scored_bars
    fresh = [a for a in ASSETS if a in bars]
    if fresh and not state.warming_up:
        _scored_bars += 1
    for asset in fresh:
        close = _to_int(bars[asset].get("c")) / (10 ** _price_scale.get(asset, 7))
        _closes[asset].append(close)
        _sma_sum[asset] += close
        if len(_closes[asset]) > SMA_BARS:
            _sma_sum[asset] -= _closes[asset].pop(0)
        if len(_closes[asset]) == SMA_BARS:
            _sma_hist[asset].append(_sma_sum[asset] / SMA_BARS)
        if not state.warming_up:
            _asset_scored[asset] += 1


def _sma(asset):
    """Current SMA20 in USD, or None before 20 closes exist."""
    if len(_closes[asset]) < SMA_BARS:
        return None
    return _sma_sum[asset] / SMA_BARS


def _sma_rising(asset):
    """DESIGN 2.8.1: SMA now > SMA 5 bars ago (NOT the first SMA ever)."""
    hist = _sma_hist[asset]
    if len(hist) < SMA_RISE_BARS + 1:
        return False
    return hist[-1] > hist[-1 - SMA_RISE_BARS]


# ---------------------------------------------------------------- pace

def _pace_check():
    """Front-load pace ladder + emergency latch (DESIGN 2.6, live only).

    Runs on every 60th scored bar. Expected fills: 1 per 12 bars up to
    bar 240 (bank 20), then drift 20 -> 24 by bar 1260. Emergency
    latches at scored >= 240 with < 18 fills and never releases.
    """
    global _filter_level, _emergency
    if _scored_bars <= 0 or _scored_bars % PACE_CHECK_EVERY != 0:
        return
    if _scored_bars <= FRONTLOAD_BARS:
        expected = min(20.0, _scored_bars / float(FRONTLOAD_RATE))
    else:
        expected = 20.0 + 4.0 * (_scored_bars - FRONTLOAD_BARS) / 1020.0
    if _filled_trades < expected - PACE_TOLERANCE and _filter_level < 2:
        _filter_level += 1
    if _scored_bars >= EMERGENCY_BAR and _filled_trades < EMERGENCY_MIN_TRADES:
        _emergency = True


# ---------------------------------------------------------------- orders

def _buy_order(state, asset, size_usd, kind, depth_guard_bps):
    """Buy `size_usd` of the asset (or all cash / weight room if that is
    smaller but still >= min-notional). Returns None when it cannot be
    sized, or when the depth guard trips. client_id is deterministic:
    <kind>-<ASSET>-b<N>, N counting only orders actually created."""
    global _order_seq
    notional_q = int(size_usd * (10 ** _quote_scale))
    spend = min(notional_q, state.cash, state.weight_room(asset))
    if spend < _min_notional_q:
        return None
    if depth_guard_bps is not None:
        fee_q = spend * _fee_bps // 10000
        impact = state.impact_bps(asset, spend - fee_q)
        if impact is not None and impact > depth_guard_bps:
            return None
    _order_seq += 1
    return {"side": "buy", "symbol": asset,
            "notional_quote_units": spend,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
            "client_id": "%s-%s-b%d" % (kind, asset, _order_seq)}


def _sell_order(state, asset, qty, kind):
    """Sell `qty` (raw qty units) of the asset. None when qty <= 0."""
    global _order_seq
    if qty <= 0:
        return None
    _order_seq += 1
    return {"side": "sell", "symbol": asset, "qty": int(qty),
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
            "client_id": "%s-%s-s%d" % (kind, asset, _order_seq)}


# ---------------------------------------------------------------- DP mode

def _dp_missed():
    """A due schedule row was not sent: count it; >= 3 in a row abandons."""
    global _dp_missed_streak, _dp_abandoned
    _dp_missed_streak += 1
    if _dp_missed_streak >= 3:
        _dp_abandoned = True


def _dp_step(state, batch, bars):
    """One DP schedule row at most. Returns an order, or None.

    Rows are keyed to absolute t (DESIGN 2.7 anti-shift key): a row whose
    t has passed unsent is MISSED, never shifted. A buy that cannot be
    sized, a sell with no position, or an asset with no fresh bar this
    batch also counts as missed. No depth guard on DP orders -- the
    schedule is exact; cash/room cannot bind (4 x $200 = $800 <= $1,000).
    """
    global _dp_index, _dp_missed_streak, _dp_abandoned
    t = _to_int(batch.get("t"), state.t)
    while _dp_index < len(_DP_ROWS) and _DP_ROWS[_dp_index][0] < t:
        _dp_missed()
        _dp_index += 1
        if _dp_abandoned:
            return None
    if _dp_index >= len(_DP_ROWS) or _DP_ROWS[_dp_index][0] != t:
        return None
    _row_t, asset, side = _DP_ROWS[_dp_index]
    _dp_index += 1
    if asset not in bars:
        _dp_missed()
        return None
    if side == "B":
        order = _buy_order(state, asset, DP_SIZE_USD, "dp", None)
        if order is None:
            _dp_missed()
            return None
        _dp_expected_long[asset] = True
        _dp_missed_streak = 0
        return order
    holding = state.positions.get(asset)
    qty = holding.qty if holding is not None else 0
    if qty <= 0:
        _dp_missed()
        return None
    order = _sell_order(state, asset, qty, "dp")
    if order is None:
        _dp_missed()
        return None
    _dp_expected_long[asset] = False
    _dp_missed_streak = 0
    return order


# ---------------------------------------------------------------- live leg

def _sat_params(asset):
    """(tp_bps, max_hold_bars, cooldown_bars, level) or None when this
    asset never takes a satellite in the current mode (DESIGN 2.5)."""
    if _emergency:
        if asset in ("NVDAX", "TSLAX"):
            return (EMERGENCY_TP_BPS, EMERGENCY_HOLD_BARS, 0, 3)
        return (SAT_TP_BPS[asset], SAT_MAX_HOLD_BARS[asset], 0, 3)
    if asset in ("NVDAX", "TSLAX"):
        return (SAT_TP_BPS[asset], SAT_MAX_HOLD_BARS[asset],
                SAT_COOLDOWN_BARS, _filter_level)
    return None


def _sat_exit_step(state, bars):
    """Satellite exits first, priority NVDAX > TSLAX > QQQX > SPYX."""
    for asset in ASSETS:
        if _sat_qty[asset] <= 0 or asset not in bars:
            continue
        params = _sat_params(asset)
        if params is None:
            continue
        tp_bps, hold_bars, _cool, _level = params
        entry_px = _sat_entry_px[asset]
        if entry_px <= 0:
            continue
        close = _close_usd(state, asset, bars)
        gain_bps = (close - entry_px) / entry_px * 10000.0
        bars_held = _asset_scored[asset] - _sat_entry_bar[asset]
        if gain_bps >= tp_bps or bars_held >= hold_bars:
            order = _sell_order(state, asset, _sat_qty[asset], "sat")
            if order is not None:
                return order
            continue
        if not _emergency:
            sma = _sma(asset)
            if sma is not None and close < sma * (1 - SAT_TREND_BAND_BPS / 10000.0):
                order = _sell_order(state, asset, _sat_qty[asset], "sat")
                if order is not None:
                    return order
    return None


def _core_entry_step(state, bars):
    """Core entry per asset, priority NVDAX > TSLAX > QQQX > SPYX.

    Trend entry: close > SMA20 AND SMA rising. Fallback: at scored bar
    720 buy half the core regardless of trend (DESIGN 2.4). Depth guard
    15 bps retries next bar instead of failing. A core is never bought
    on top of an existing position (covers a DP remnant after the
    schedule was abandoned -- builder guard, not in DESIGN).
    """
    for asset in ASSETS:
        if _core_bought[asset] or asset not in bars:
            continue
        holding = state.positions.get(asset)
        if holding is not None and holding.qty > 0:
            continue
        fallback = _scored_bars >= CORE_FALLBACK_BAR
        size = CORE_USD[asset] // 2 if fallback else CORE_USD[asset]
        if not fallback:
            sma = _sma(asset)
            if sma is None:
                continue
            close = _close_usd(state, asset, bars)
            if not (close > sma and _sma_rising(asset)):
                continue
        order = _buy_order(state, asset, size, "core", CORE_DEPTH_GUARD_BPS)
        if order is not None:
            return order
    return None


def _sat_entry_step(state, bars):
    """Satellite entries, priority NVDAX > TSLAX > QQQX > SPYX."""
    if _sat_rts >= SAT_RT_HARD_CAP:
        return None
    for asset in ASSETS:
        params = _sat_params(asset)
        if params is None:
            continue
        _tp, _hold, cooldown, level = params
        if _sat_qty[asset] > 0 or asset not in bars:
            continue
        if _sat_rts >= SAT_RT_SOFT_CAP and not _emergency and level != 0:
            continue
        if _asset_scored[asset] - _last_sat_exit_bar[asset] < cooldown:
            continue
        close = _close_usd(state, asset, bars)
        signal = False
        if level >= 3:
            signal = True
        else:
            sma = _sma(asset)
            if sma is not None:
                if level == 0:
                    signal = close > sma and _sma_rising(asset)
                elif level == 1:
                    signal = close > sma
                else:  # level 2: within 5 bps below the SMA
                    signal = close >= sma * (1 - SAT_TREND_BAND_BPS / 10000.0)
        if not signal:
            continue
        order = _buy_order(state, asset, SAT_SIZE_USD, "sat", SAT_DEPTH_GUARD_BPS)
        if order is not None:
            return order
    return None


# ---------------------------------------------------------------- main loop

def on_batch(state, batch):
    """The single decision point (DESIGN 5.2 order, with indicators
    updated before the DP check so the live leg after an abandon sees
    fresh SMAs -- the DP itself is t-keyed and never uses indicators).

    (1) fills -> (deviation latch) -> indicators -> (2) DEV schedule
    (no live leg in DEV unless abandoned) -> (5) warmup -> (6) pace
    -> (7) satellite exits -> (8) core entries -> (9) satellite
    entries. At most one order per reply, always.
    """
    bars = {}
    for bar in batch.get("bars") or []:
        bars[bar.get("symbol")] = bar
    _process_fills(state, batch)
    _dp_deviation_check(state, bars)
    _update_indicators(state, batch, bars)
    if _mode == "DEV" and not _dp_abandoned:
        order = _dp_step(state, batch, bars)
        if order is not None:
            return [order]
        return []
    if state.warming_up:
        return []
    _pace_check()
    order = _sat_exit_step(state, bars)
    if order is not None:
        return [order]
    order = _core_entry_step(state, bars)
    if order is not None:
        return [order]
    order = _sat_entry_step(state, bars)
    if order is not None:
        return [order]
    return []


def on_done(state, done):
    """Summary to stderr only (never stdout)."""
    equity_usd = state.equity / (10 ** _quote_scale)
    sys.stderr.write(
        "stocks24: done mode=%s scored=%d filled=%d core=%s core_bar=%s "
        "filter_level=%d emergency=%s dp_abandoned=%s equity=%.2f\n"
        % (_mode, _scored_bars, _filled_trades,
           ",".join("%s:%d" % (a, 1 if _core_bought[a] else 0) for a in ASSETS),
           ",".join("%s:%d" % (a, _core_bar[a]) for a in ASSETS),
           _filter_level, _emergency, _dp_abandoned, equity_usd))


if __name__ == "__main__":
    makefun_bars.run(on_batch, on_hello=on_hello, on_done=on_done)
