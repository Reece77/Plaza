"""Rivals' plazas (PL-M7a sub-task 3): strength bands, pressure on the player's plazas and
the `RivalHolding` area rule.

A rival's holdings run through sim-core's `run_areas`, Plaza's first `AreaRule`: one rule per
plaza on the map (keyed by plaza id, so a rule's index and its draws never move), the figure
who holds it is the owner, and the owner's quality is the rival's strength there (its members
per plaza against `members_full`). Control and loyalty drift toward their targets; the noise
is the machinery's quality draw, on `rival_org` (the brief's stream), keyed (area index,
rival id): a rival's own month draws on (kind, ordinal), and the two keys could meet only if
a rival's ordinal reached its id (100 or more splinters), so they never share a stream.

A rival next to a plaza the player holds or claims presses on its control target by the
rival's strength band ("Pressure from the Valle network (strong)").
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Final

from simcore.interfaces import AreaContext, AreaOutcome, run_areas
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.rivals_data import BP, RivalsBalance
from plaza.sim.rivals_state import Rival, Rivals
from plaza.sim.territory_state import Territory

AREA_STREAM: Final = "rival_org"  # passed to run_areas, key (area_index, rival_id)
AREA_PREFIX: Final = "plaza:"
BANDS: Final = ("weak", "fair", "strong", "dominant")


def strength_band(bal: RivalsBalance, rival: Rival) -> int:
    """0 weak, 1 fair, 2 strong, 3 dominant: by members against `strength_bands` (PL-M7b
    reads strength in full; the band is what the player sees)."""
    return sum(rival.members >= line for line in bal.strength_bands)


def band_name(bal: RivalsBalance, rival: Rival) -> str:
    return BANDS[strength_band(bal, rival)]


@dataclass(frozen=True, slots=True)
class RivalPressure:
    bp: int
    rival_id: int
    name: str
    band: str


def rival_pressure(state: CoreState, data: GameData) -> dict[int, RivalPressure]:
    """The strongest rival pressure on each plaza the player holds or claims: the largest
    `holdings.pressure_bp` of any active rival holding an adjacent plaza (ties to the lower
    id)."""
    bal = data.balance.rivals
    rivals = state.sub(Rivals)
    if not bal.enabled or not rivals.rivals:
        return {}
    neighbours = data.plazas.neighbours()
    ids = {p.key: p.id for p in data.plazas.plazas}
    keys = {p.id: p.key for p in data.plazas.plazas}
    near: dict[int, list[Rival]] = {}
    for r in rivals.active():
        for pid in r.held_ids():
            for n in neighbours[keys[pid]]:
                near.setdefault(ids[n], []).append(r)
    out: dict[int, RivalPressure] = {}
    for hold in state.sub(Territory).holds:
        best: RivalPressure | None = None
        for r in sorted(near.get(hold.plaza_id, ()), key=lambda r: r.id):
            band = strength_band(bal, r)
            bp = bal.holdings.pressure_bp[band]
            if best is None or bp > best.bp:
                best = RivalPressure(bp, r.id, r.name, BANDS[band])
        if best is not None and best.bp > 0:
            out[hold.plaza_id] = best
    return out


def control_target_bp(bal: RivalsBalance, quality: float) -> int:
    h = bal.holdings
    return min(max(h.base_bp + round(h.quality_span_bp * quality), 0), BP)


def _step(current: int, target: int, drift_bp: int) -> int:
    return min(max(current + round((target - current) * drift_bp / BP), 0), BP)


class RivalHolding:
    """One plaza's month for the rival holding it (sim-core's `AreaRule`). A plain class: the
    protocol's `key: str` is a settable attribute, which a frozen dataclass's field does not
    satisfy under mypy (a note for the 1.0 report)."""

    __slots__ = ("key", "plaza_id")

    def __init__(self, key: str, plaza_id: int) -> None:
        self.key = key
        self.plaza_id = plaza_id

    def month(self, ctx: AreaContext) -> AreaOutcome:
        data = ctx.data
        assert isinstance(data, GameData)
        bal = data.balance.rivals
        rivals = ctx.state.sub(Rivals)
        rival = rivals.rival(ctx.entity_id)
        holding = None if rival is None else rival.holding(self.plaza_id)
        if rival is None or holding is None:
            return AreaOutcome(ctx.state)
        h = bal.holdings
        control = _step(holding.control_bp, control_target_bp(bal, ctx.quality), h.drift_bp)
        loyalty = _step(holding.loyalty_bp, h.loyalty_target_bp, h.loyalty_drift_bp)
        new = replace(
            holding,
            control_bp=control,
            loyalty_bp=loyalty,
            last_change_bp=control - holding.control_bp,
        )
        return AreaOutcome(ctx.state.with_sub(rivals.put(rival.put_holding(new))))


def holding_rules(data: GameData) -> tuple[RivalHolding, ...]:
    """One rule per plaza on the map, keyed so the order is the plaza id's."""
    return tuple(RivalHolding(f"{AREA_PREFIX}{p.id:03d}", p.id) for p in data.plazas.plazas)


def owners(state: CoreState, data: GameData) -> Mapping[tuple[int, str], float]:
    """(rival id, area key) -> the rival's quality share there: its members per plaza held
    against `members_full`, capped at 1."""
    full = data.balance.rivals.holdings.members_full
    out: dict[tuple[int, str], float] = {}
    for r in state.sub(Rivals).active():
        count = max(len(r.holdings), 1)
        share = min(r.members / count / full, 1.0)
        for h in r.holdings:
            out[(r.id, f"{AREA_PREFIX}{h.plaza_id:03d}")] = share
    return out


def holdings_month(state: CoreState, rng: RngFactory, data: GameData) -> CoreState:
    """Every rival holding's month through `run_areas` (no entries: tax posts with the
    rival's month)."""
    bal = data.balance.rivals
    out = run_areas(
        state,
        holding_rules(data),
        owners(state, data),
        rng,
        AREA_STREAM,
        spread=bal.holdings.spread,
        data=data,
    )
    return out.state
