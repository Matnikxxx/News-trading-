"""Payout definitions and trade simulation on real 1-second bid/ask paths.

Payout definitions for a stake S and multiplier M (both supported, reported separately):
  total_payout     : M is the TOTAL returned. 2x on $100 -> $200 back, profit $100. profit = (M-1)*S
  profit_multiple  : M is the PROFIT. 2x on $100 -> $100 stake + $200 profit.       profit = M*S

simulate_trade walks the path second by second:
  * long enters at ASK, exits at BID; short enters at BID, exits at ASK (real spread).
  * stop fills at the stop or worse (gap: the best price actually traded in that second).
  * if stop and target are both touched inside the same second the order is unknown:
    outcome = "ambiguous" (pnl not invented; conservative accounting treats it as a stop).
  * extra slippage (price units) is added adversely on entry and stop fills.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from config.settings import INSTRUMENTS
from money_management.leverage import size_position, usd_per_unit_move

BEFORE = 30  # path row 0 = T-30s
BH, BL, BC, AH, AL, AC = range(6)


def target_profit(stake: float, multiple: float, definition: str) -> float:
    if definition == "total_payout":
        return (multiple - 1) * stake
    if definition == "profit_multiple":
        return multiple * stake
    raise ValueError(definition)


@dataclass
class TradeResult:
    status: str          # target | stop | time | ambiguous | no_data | infeasible
    side: int
    entry: float = np.nan
    exit: float = np.nan
    pnl: float = np.nan
    pnl_conservative: float = np.nan
    units: float = np.nan
    margin: float = np.nan
    notional: float = np.nan
    hold_s: int = 0
    spread_cost: float = np.nan

    def dict(self):
        return asdict(self)


def simulate_trade(path: np.ndarray, inst: str, side: int, stake: float, stop_dist: float,
                   target_dist: float | None, exit_at_s: int = 60, entry_offset_s: int = -10,
                   mode: str = "risk", leverage: float = 1000, slippage: float = 0.0,
                   equity: float | None = None) -> TradeResult:
    """side +1 long / -1 short. entry_offset_s / exit_at_s are seconds relative to release T
    (entry -10 = pre-positioned 10 s before release; exit 60 = first-candle close)."""
    i0 = BEFORE + entry_offset_s
    if path is None or i0 < 0 or i0 >= len(path) or np.isnan(path[i0, BC]) or np.isnan(path[i0, AC]):
        return TradeResult("no_data", side)
    entry = (path[i0, AC] if side > 0 else path[i0, BC]) + side * slippage
    sz = size_position(inst, float(entry), stake, stop_dist, mode, leverage, equity)
    if not sz.feasible:
        return TradeResult("infeasible", side, entry=float(entry), margin=sz.margin)
    stop = entry - side * sz.stop_dist
    tgt = entry + side * target_dist if target_dist else None
    upm = usd_per_unit_move(inst, float(entry))
    comm = INSTRUMENTS[inst]["commission"] * sz.units / INSTRUMENTS[inst]["contract"]
    spread_cost = float((path[i0, AC] - path[i0, BC]) * sz.units * upm)
    last = min(len(path) - 1, BEFORE + exit_at_s - 1)  # row covering the second ending at T+exit_at_s
    i = last
    status, exit_px = "time", None
    for i in range(i0 + 1, last + 1):
        hi, lo = (path[i, BH], path[i, BL]) if side > 0 else (path[i, AH], path[i, AL])
        if np.isnan(hi):
            continue
        hit_stop = lo <= stop if side > 0 else hi >= stop
        hit_tgt = tgt is not None and (hi >= tgt if side > 0 else lo <= tgt)
        if hit_stop and hit_tgt:
            status, exit_px = "ambiguous", None
            break
        if hit_stop:
            worst_in_sec = hi if side > 0 else lo  # whole second gapped past the stop -> best traded price
            exit_px = (min(stop, worst_in_sec) if side > 0 else max(stop, worst_in_sec)) - side * slippage
            status = "stop"
            break
        if hit_tgt:
            status, exit_px = "target", tgt
            break
    else:
        i = last
    if status == "time":
        exit_px = path[last, BC] if side > 0 else path[last, AC]
    pnl = np.nan if exit_px is None else float((exit_px - entry) * side * sz.units * upm - comm)
    stop_pnl = float((stop - side * slippage - entry) * side * sz.units * upm - comm)
    return TradeResult(status, side, float(entry), float(exit_px) if exit_px is not None else np.nan,
                       pnl, stop_pnl if status == "ambiguous" else pnl, sz.units, sz.margin, sz.notional,
                       int(i - i0), spread_cost)
