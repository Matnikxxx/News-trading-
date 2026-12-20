"""Position sizing, margin and P&L in USD for every instrument (hypothetical 1:1000 default).

Two sizing modes, kept separate because they mean different things:
  risk  : the allocation is the MAXIMUM PLANNED LOSS. Units are sized so the stop costs
          exactly `stake`. Margin used is whatever that position needs at the leverage.
  margin: the allocation is the MARGIN posted. Units = stake * leverage / notional per unit.
          The stop is placed where the loss equals the stake, but gaps/slippage can lose MORE.
A $100 margin allocation is NOT a $100 maximum loss: the simulator reports actual fills.
"""
from __future__ import annotations

from dataclasses import dataclass

from config.settings import INSTRUMENTS

DEFAULT_LEVERAGE = 1000


def usd_per_unit_move(inst: str, price: float) -> float:
    """USD P&L of 1 unit for a 1.0 price move."""
    return 1.0 if INSTRUMENTS[inst]["quote_usd"] == "direct" else 1.0 / price


def notional_usd(inst: str, units: float, price: float) -> float:
    return units * price * usd_per_unit_move(inst, price)


@dataclass
class Sizing:
    units: float
    lots: float
    notional: float
    margin: float
    stop_dist: float
    max_planned_loss: float
    pip_value: float
    feasible: bool
    note: str = ""


def size_position(inst: str, price: float, stake: float, stop_dist: float, mode: str = "risk",
                  leverage: float = DEFAULT_LEVERAGE, equity: float | None = None) -> Sizing:
    spec = INSTRUMENTS[inst]
    upm = usd_per_unit_move(inst, price)
    if mode == "risk":
        units = stake / (stop_dist * upm)
    elif mode == "margin":
        units = stake * leverage / (price * upm)
        stop_dist = stake / (units * upm)
    else:
        raise ValueError(mode)
    notional = notional_usd(inst, units, price)
    margin = notional / leverage
    feasible = equity is None or margin <= equity
    commission = spec["commission"] * units / spec["contract"]
    return Sizing(units=units, lots=units / spec["contract"], notional=notional, margin=margin,
                  stop_dist=stop_dist, max_planned_loss=stake + commission,
                  pip_value=spec["pip"] * units * upm, feasible=feasible,
                  note="" if feasible else f"margin {margin:.2f} exceeds equity {equity:.2f}")


def move_for_profit(inst: str, price: float, units: float, profit: float) -> float:
    """Price distance needed for `profit` USD on `units`."""
    return profit / (units * usd_per_unit_move(inst, price))
