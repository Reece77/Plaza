"""Territory: the plazas as live state (PL-M3a; ADR PL-0004; spec 9).

A plaza is held by an organisation or by nobody (`UNALIGNED`, until PL-M7's rivals). Only
plazas the player holds or claims carry a record (`PlazaHold`); every other plaza is
unaligned. A held plaza has control and local loyalty (0-10,000 basis points, shown 0-100), a
tax level and the player's monthly upkeep and patronage there.

Each month (the `territory` phase, after `people`; Reece's decision 5) control drifts toward a
target set by the members working the plaza (weighted by role, Reece's decision 3), upkeep,
local loyalty and the plaza's standing pressure; loyalty drifts toward a target set by
patronage and the tax level (restraint, Reece's decision 4). Below a threshold a held plaza
is contested, and keeps its holder: nothing resolves a contest before PL-M7.

A claim (Reece's amendment to question 1) starts when a crew or cell is assigned to an
unaligned plaza next to a held one. It is contested from the start, at low control; it
becomes held when its control reaches the clearing threshold, pays no tax meanwhile, costs
its upkeep and patronage, and lapses to unaligned when no unit works it.

Every term is built from displayed values (roles, headcount, money, control and loyalty
themselves), so the Explain breakdowns are exact and reveal no hidden value (SC-0008).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Final

from simcore.interfaces import KpiValue, WorkItem, gather_work
from simcore.kernel.ledger import LedgerEntry, LedgerLine
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.org.rules import OrgView
from simcore.state import CoreState

from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.conflict_state import Conflict
from plaza.sim.council import penalised_plazas
from plaza.sim.custody import leader_share
from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.research.modifiers import player_factor_bp, scale
from plaza.sim.state import PLAYER_ORG_ID, CellLevels
from plaza.sim.structure import active_units, known_by
from plaza.sim.territory_data import BP, TerritoryBalance
from plaza.sim.territory_state import PlazaHold, Territory
from plaza.sim.world_data import Plaza

PLAZA_TAX: Final = "D4100_plaza_tax"
PLAZA_UPKEEP: Final = "D5600_plaza_upkeep"
PATRONAGE: Final = "D5700_patronage"
PLAZA_DIM: Final = "plaza"  # the ledger dimension naming a plaza by key
TAX_SOURCE: Final = "plaza_tax"


# --- the map --------------------------------------------------------------------------------


def plaza_by_id(data: GameData, plaza_id: int) -> Plaza | None:
    return next((p for p in data.plazas.plazas if p.id == plaza_id), None)


def neighbour_ids(data: GameData, plaza_id: int) -> tuple[int, ...]:
    plaza = plaza_by_id(data, plaza_id)
    if plaza is None:
        return ()
    by_key = {p.key: p.id for p in data.plazas.plazas}
    return tuple(sorted(by_key[k] for k in data.plazas.neighbours()[plaza.key]))


def tax_base_cents(terms: TerritoryBalance, plaza: Plaza) -> int:
    """A month's tax at full control and the standard level: the kind's norm times trade, and
    the start plaza's `start_tax_bp` (PL-M10)."""
    base = terms.kinds[plaza.kind].tax_cents * plaza.trade_bp // BP
    if plaza.key == terms.start_plaza:
        base = base * terms.start_tax_bp // BP
    return base


def garrison(terms: TerritoryBalance, plaza: Plaza) -> float:
    """Weighted members working the plaza for full presence: the kind's norm times trade."""
    return terms.kinds[plaza.kind].garrison * plaza.trade_bp / BP


# --- New game ------------------------------------------------------------------------------


def start_territory(data: GameData, turn: int) -> Territory:
    """The start plaza held at the start control and loyalty; the other plazas unaligned."""
    terms = data.balance.territory
    plaza = data.plazas.plaza(terms.start_plaza)
    assert plaza is not None  # check_consistency
    hold = PlazaHold(
        plaza_id=plaza.id,
        holder=PLAYER_ORG_ID,
        claim=False,
        control_bp=terms.start_control_bp,
        loyalty_bp=terms.start_loyalty_bp,
        contested=terms.start_control_bp < terms.control.contest_below_bp,
        tax_level=terms.default_tax_level,
        since_turn=turn,
    )
    return Territory(holds=(hold,), home_plaza_id=plaza.id)


def new_claim(data: GameData, plaza_id: int, turn: int) -> PlazaHold:
    terms = data.balance.territory
    return PlazaHold(
        plaza_id=plaza_id,
        holder=PLAYER_ORG_ID,
        claim=True,
        control_bp=terms.claim_control_bp,
        loyalty_bp=terms.claim_loyalty_bp,
        contested=True,
        tax_level=terms.default_tax_level,
        since_turn=turn,
    )


# --- who works where ------------------------------------------------------------------------


def plaza_of_members(terr: Territory, view: OrgView) -> dict[int, int]:
    """Each active member's plaza: their unit's, else the nearest assigned unit above it,
    else the home plaza (Reece's decision 8). The leader works the home plaza."""
    assigned = dict(terr.assignments)
    out: dict[int, int] = {}
    for pid, unit_id in sorted(view.unit_of.items()):
        plaza = next(
            (assigned[u] for u in view.unit_chain(unit_id) if u in assigned),
            terr.home_plaza_id,
        )
        out[pid] = plaza
    return out


def plaza_key_of_members(
    state: CoreState, data: GameData, view: OrgView
) -> tuple[dict[int, str], str | None]:
    """Each active member's plaza by key (the people areas), and the home plaza's key."""
    keys = {p.id: p.key for p in data.plazas.plazas}
    terr = state.sub(Territory)
    areas = {
        pid: keys[plaza] for pid, plaza in plaza_of_members(terr, view).items() if plaza in keys
    }
    return areas, keys.get(terr.home_plaza_id)


def home_areas_by_zone(state: CoreState, data: GameData) -> dict[str, str]:
    """Each zone's lowest-id held plaza by key: a recruit's home plaza in that region."""
    held = set(state.sub(Territory).held_ids())
    out: dict[str, str] = {}
    for plaza in data.plazas.plazas:
        if plaza.id in held and plaza.zone not in out:
            out[plaza.zone] = plaza.key
    return out


def weights_by_plaza(
    state: CoreState, data: GameData, view: OrgView
) -> tuple[dict[int, float], dict[int, int]]:
    """(weighted presence, headcount) of the members working each plaza."""
    members = state.sub(Members)
    rw = data.balance.territory.role_weight
    leader, share = leader_share(state, data)  # PL-M10c
    weight: dict[int, float] = {}
    count: dict[int, int] = {}
    for pid, plaza in plaza_of_members(state.sub(Territory), view).items():
        person = members.person(pid)
        if person is None:
            continue
        own = rw.of(person.role) * (share if pid == leader else 1.0)  # PL-M10c: custody
        weight[plaza] = weight.get(plaza, 0.0) + own
        count[plaza] = count.get(plaza, 0) + 1
    return weight, count


def plaza_exposure_bp(state: CoreState, data: GameData, view: OrgView) -> dict[int, int]:
    """Each member's plaza exposure (PL-M2 question 2, accepted; ADR PL-0013): the share of
    the organisation's held and claimed plazas they can name, in basis points. A member can
    name the plaza they work and the plazas worked by the members they can name (PL-M2's
    `known_by`, unchanged); the leader knows them all."""
    terr = state.sub(Territory)
    ours = {h.plaza_id for h in terr.holds}
    if not ours:
        return {p: 0 for p in view.unit_of}
    where = plaza_of_members(terr, view)
    known = known_by(view, state.sub(CellLevels), data.org.default_level)
    out: dict[int, int] = {}
    for pid in sorted(view.unit_of):
        named = {where[pid]} | {where[q] for q in known.get(pid, frozenset()) if q in where}
        if pid == view.root_leader_id:
            named = set(ours)
        out[pid] = BP * len(named & ours) // len(ours)
    return out


# --- targets ---------------------------------------------------------------------------------


def _saturating(max_bp: int, spent_cents: int, half_cents: int) -> int:
    """max_bp x spent / (spent + half), in integers: approaches max_bp without reaching it."""
    if spent_cents <= 0 or max_bp <= 0:
        return 0
    return max_bp * spent_cents // (spent_cents + max(half_cents, 1))


def _clamp(value: int) -> int:
    return min(max(value, 0), BP)


@dataclass(frozen=True, slots=True)
class ControlTarget:
    """The control target's terms, in points of 10,000 (Explain shows them / 100)."""

    base: int
    presence: int
    spending: int
    loyalty: int
    pressure: int
    weight: float  # the weighted members working the plaza
    members: int
    garrison: float
    no_holder: int = 0  # PL-M6: a plaza beyond the leader's own with no holder (Reece's decision 2)
    heat: int = 0  # PL-M5a: pressure by the plaza's heat band
    rival: int = 0  # PL-M7a: pressure from the strongest rival next door, by its band

    @property
    def target(self) -> int:
        gains = self.base + self.presence + self.spending + self.loyalty
        return _clamp(gains - self.pressure - self.no_holder - self.heat - self.rival)


@dataclass(frozen=True, slots=True)
class LoyaltyTarget:
    base: int
    patronage: int
    tax_level: int

    @property
    def target(self) -> int:
        return _clamp(self.base + self.patronage + self.tax_level)


def control_target(
    data: GameData,
    plaza: Plaza,
    hold: PlazaHold,
    weight: float,
    members: int,
    no_holder_bp: int = 0,
    heat_bp: int = 0,
    rival_bp: int = 0,
) -> ControlTarget:
    terms = data.balance.territory
    c = terms.control
    need = garrison(terms, plaza)
    presence = round(c.presence_max_bp * min(1.0, weight / need)) if need > 0 else 0
    base = tax_base_cents(terms, plaza)
    return ControlTarget(
        base=c.base_bp,
        presence=presence,
        spending=_saturating(c.spend_max_bp, hold.upkeep_cents, base * c.spend_half_bp // BP),
        loyalty=c.loyalty_span_bp * (hold.loyalty_bp - BP // 2) // (BP // 2),
        pressure=terms.kinds[plaza.kind].pressure_bp,
        weight=weight,
        members=members,
        garrison=need,
        no_holder=no_holder_bp,
        heat=heat_bp,
        rival=rival_bp,
    )


def loyalty_target(data: GameData, plaza: Plaza, hold: PlazaHold) -> LoyaltyTarget:
    terms = data.balance.territory
    lt = terms.loyalty
    base = tax_base_cents(terms, plaza)
    return LoyaltyTarget(
        base=lt.base_bp,
        patronage=_saturating(
            lt.patronage_max_bp, hold.patronage_cents, base * lt.patronage_half_bp // BP
        ),
        tax_level=terms.tax_levels[hold.tax_level].loyalty_bp if hold.held else 0,
    )


def _heat_pressure(state: CoreState, data: GameData, view: OrgView) -> dict[int, int]:
    """PL-M5a: the control pressure each plaza's heat band adds (`plaza.sim.heat`)."""
    from plaza.sim.heat import heat_pressure_bp

    return heat_pressure_bp(state, data, view)


def _rival_pressure(state: CoreState, data: GameData) -> dict[int, int]:
    """PL-M7a: the control pressure the strongest rival next door adds
    (`plaza.sim.rivals_holdings`)."""
    from plaza.sim.rivals_holdings import rival_pressure

    return {pid: p.bp for pid, p in rival_pressure(state, data).items()}


def drift(current: int, target: int, drift_bp: int) -> int:
    """The month's move toward the target, before noise: `drift_bp` of the gap, rounded."""
    return round((target - current) * drift_bp / BP)


# --- yield -------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class YieldBreakdown:
    tax_base_cents: int
    level_bp: int
    control_bp: int
    contested_bp: int  # 10,000 when not contested
    claim: bool

    @property
    def yield_cents(self) -> int:
        if self.claim:
            return 0
        return self.tax_base_cents * self.level_bp * self.control_bp * self.contested_bp // (BP**3)


def yield_breakdown(data: GameData, plaza: Plaza, hold: PlazaHold) -> YieldBreakdown:
    terms = data.balance.territory
    return YieldBreakdown(
        tax_base_cents=tax_base_cents(terms, plaza),
        level_bp=terms.tax_levels[hold.tax_level].yield_bp,
        control_bp=hold.control_bp,
        contested_bp=terms.contested_yield_bp if hold.contested else BP,
        claim=hold.claim,
    )


class PlazaTaxes:
    """A `WorkSource` (sim-core interfaces): one item per held plaza, its month's yield at
    its current control. The territory phase posts what `gather_work` returns."""

    key = TAX_SOURCE

    def __init__(self, data: GameData) -> None:
        self._data = data

    def work(self, state: CoreState, entity_id: int) -> Iterable[WorkItem]:
        terr = state.sub(Territory)
        for hold in terr.holds:
            plaza = plaza_by_id(self._data, hold.plaza_id)
            if hold.holder != entity_id or hold.claim or plaza is None:
                continue
            value = yield_breakdown(self._data, plaza, hold).yield_cents
            yield WorkItem(self.key, hold.plaza_id, 1, value)


# --- the month ------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class TerritoryMonth:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def log_item(turn: int, template: str, plaza: Plaza, **params: int | str) -> LogItem:
    ordered = tuple(sorted({"plaza": plaza.name, **params}.items()))
    return LogItem(
        turn=turn,
        entity_id=PLAYER_ORG_ID,
        kind=template,
        message=", ".join(f"{k}={v}" for k, v in ordered),
        template=template,
        params=ordered,
        link_kind="plaza",
        link_id=plaza.id,
    )


def _entry(turn: int, memo: str, debit: str, credit: str, amount: int, plaza: Plaza) -> LedgerEntry:
    dims = ((PLAZA_DIM, plaza.key),)
    return LedgerEntry(
        turn,
        PLAYER_ORG_ID,
        memo,
        (LedgerLine(debit, amount, dims=dims), LedgerLine(credit, -amount, dims=dims)),
        book=DIRTY,
    )


def _known(data: GameData, plaza_id: int) -> Plaza:
    plaza = plaza_by_id(data, plaza_id)
    assert plaza is not None
    return plaza


def lapse_if_unworked(
    state: CoreState, data: GameData, plaza_id: int | None
) -> tuple[CoreState, tuple[LogItem, ...]]:
    if plaza_id is None:
        return state, ()
    terr = state.sub(Territory)
    hold = terr.hold(plaza_id)
    if hold is None or not hold.claim or terr.units_at(plaza_id):
        return state, ()
    item = log_item(state.turn, "claim_lapsed", _known(data, plaza_id))
    return state.with_sub(terr.drop(plaza_id)), (item,)


def forget_units(state: CoreState, data: GameData) -> tuple[CoreState, tuple[LogItem, ...]]:
    """Drop the assignments of units no longer active (dissolved), and lapse any claim left
    with no unit. Called after every structure action and at the start of the territory
    phase; nothing changes while every assigned unit is active."""
    terr = state.sub(Territory)
    active = {u.id for u in active_units(state)}
    kept = tuple(a for a in terr.assignments if a[0] in active)
    if kept == terr.assignments:
        return state, ()
    gone = {p for u, p in terr.assignments if u not in active}
    state = state.with_sub(replace(terr, assignments=kept))
    logs: list[LogItem] = []
    for plaza_id in sorted(gone):
        state, lapsed = lapse_if_unworked(state, data, plaza_id)
        logs += lapsed
    return state, tuple(logs)


def lapse_claims(state: CoreState, data: GameData) -> tuple[CoreState, tuple[LogItem, ...]]:
    """A claim no unit works lapses to unaligned (Reece's amendment)."""
    terr = state.sub(Territory)
    logs: list[LogItem] = []
    for hold in terr.holds:
        if hold.claim and not terr.units_at(hold.plaza_id):
            terr = terr.drop(hold.plaza_id)
            plaza = plaza_by_id(data, hold.plaza_id)
            assert plaza is not None
            logs.append(log_item(state.turn, "claim_lapsed", plaza))
    return state.with_sub(terr), tuple(logs)


def settle_waiting(state: CoreState, data: GameData) -> tuple[CoreState, tuple[LogItem, ...]]:
    """PL-M10c (PL-M8b follow-up 4; ADR PL-0010 amended): a unit sent to a plaza a rival holds
    or claims opens a war and lays no claim, so no two organisations ever claim one plaza
    (PL-M7a's invariant). Once the plaza is in no active war and the player has no hold on it:
    if no one holds or claims it and the player holds a plaza next to it, the player's claim
    starts; otherwise the unit is withdrawn. A plaza the player took in the war is held, and
    its units stay. No draw."""
    from plaza.sim.holders import claimant_of, holder_of
    from plaza.sim.territory_state import UNALIGNED

    terr = state.sub(Territory)
    at_war = state.sub(Conflict).contested_ids()
    waiting = [(u, p) for u, p in terr.assignments if terr.hold(p) is None and p not in at_war]
    if not waiting:
        return state, ()
    logs: list[LogItem] = []
    units = {u.id: u for u in active_units(state)}
    for unit_id, plaza_id in waiting:
        if terr.hold(plaza_id) is not None:  # a second unit there: the claim has started
            continue
        plaza = _known(data, plaza_id)
        held = set(terr.held_ids())
        free = holder_of(state, plaza_id) == UNALIGNED and claimant_of(state, plaza_id) == UNALIGNED
        unit = units.get(unit_id)
        name = "" if unit is None else unit.name
        if free and held.intersection(data.regions.neighbours(plaza_id)):
            terr = terr.put(new_claim(data, plaza_id, state.turn))
            logs.append(log_item(state.turn, "claim_started", plaza, unit=name))
        else:
            terr = terr.assign(unit_id, None)
            logs.append(log_item(state.turn, "claim_blocked", plaza, unit=name))
        state = state.with_sub(terr)
    return state.with_sub(terr), tuple(logs)


def gate_spending(
    state: CoreState, cash: int | None, patronage_bp: int = BP
) -> tuple[CoreState, dict[int, tuple[int, int]], tuple[LogItem, ...]]:
    """PL-M10c (ADR PL-0003 amended): each held or claimed plaza's upkeep, then patronage, in
    plaza id order, paid while dirty cash covers it; the rest is not spent and not owed. Returns
    each plaza's (upkeep, patronage) paid; with no `cash`, everything as set. `patronage_bp`
    (PL-M11): the player's `plaza.patronage_cost` factor on what the patronage set costs."""
    from plaza.sim.books_state import Unpaid
    from plaza.sim.unpaid import record_unpaid

    terr = state.sub(Territory)
    paid: dict[int, tuple[int, int]] = {}
    unpaid: list[Unpaid] = []
    for hold in terr.holds:
        due = scale(hold.patronage_cents, patronage_bp)
        up, pat = hold.upkeep_cents, due
        if cash is not None:
            up = min(up, max(0, cash))
            cash -= up
            pat = min(pat, max(0, cash))
            cash -= pat
            unpaid += [
                Unpaid("upkeep", hold.plaza_id, state.turn, hold.upkeep_cents - up),
                Unpaid("patronage", hold.plaza_id, state.turn, due - pat),
            ]
        paid[hold.plaza_id] = (up, pat)
    if cash is None:
        return state, paid, ()
    state, line = record_unpaid(state, ("upkeep", "patronage"), tuple(unpaid))
    return state, paid, line


def territory_month(
    state: CoreState,
    rng: RngFactory,
    data: GameData,
    view: OrgView,
    dirty_cash: int | None = None,
) -> TerritoryMonth:
    """The territory phase's body: lapsed claims, then each held or claimed plaza's control
    and loyalty in id order (one generator per plaza from row 23 `plaza`, key (plaza_id,):
    control noise, then loyalty noise), contested and won claims, then the month's tax and
    spending as dirty-book entries."""
    terms = data.balance.territory
    state, forgot = forget_units(state, data)
    state, lapse_log = lapse_claims(state, data)
    state, waited = settle_waiting(state, data)  # PL-M10c
    r_patronage = player_factor_bp(state, data, "plaza.patronage_cost")  # PL-M11
    state, paid, gated = gate_spending(state, dirty_cash, r_patronage)  # PL-M10c
    logs: list[LogItem] = [*forgot, *lapse_log, *waited, *gated]
    terr = state.sub(Territory)
    weights, counts = weights_by_plaza(state, data, view)
    c, lt = terms.control, terms.loyalty
    penalised = penalised_plazas(state, data)  # PL-M6
    penalty = data.balance.council.no_holder_penalty_bp
    pressure = _heat_pressure(state, data, view)  # PL-M5a
    rivals = _rival_pressure(state, data)  # PL-M7a
    at_war = state.sub(Conflict).contested_ids()  # PL-M7b: a claim in a war waits for its end
    for hold in terr.holds:
        plaza = plaza_by_id(data, hold.plaza_id)
        assert plaza is not None
        up, pat = paid[hold.plaza_id]
        # PL-M11: the patronage paid buys at the full rate (all of it, when paid in full)
        bought = (
            hold.patronage_cents
            if pat >= scale(hold.patronage_cents, r_patronage)
            else pat * BP // r_patronage
        )
        spent = replace(hold, upkeep_cents=up, patronage_cents=bought)  # PL-M10c: what was paid
        ct = control_target(
            data,
            plaza,
            spent,
            weights.get(plaza.id, 0.0),
            counts.get(plaza.id, 0),
            penalty if plaza.id in penalised else 0,
            pressure.get(plaza.id, 0),
            rivals.get(plaza.id, 0),
        )
        ly = loyalty_target(data, plaza, spent)
        gen = rng.stream(state.turn, "plaza", plaza.id)
        noise_c = round(float(gen.normal(0.0, c.noise_sd_bp)))
        noise_l = round(float(gen.normal(0.0, lt.noise_sd_bp)))
        control = _clamp(hold.control_bp + drift(hold.control_bp, ct.target, c.drift_bp) + noise_c)
        loyalty = _clamp(hold.loyalty_bp + drift(hold.loyalty_bp, ly.target, lt.drift_bp) + noise_l)
        new = replace(
            hold,
            control_bp=control,
            loyalty_bp=loyalty,
            last_change_bp=control - hold.control_bp,
            last_noise_bp=noise_c,
        )
        if hold.claim:
            if control >= c.contest_clear_bp and plaza.id not in at_war:  # PL-M7b
                new = replace(new, claim=False, contested=False, since_turn=state.turn)
                logs.append(log_item(state.turn, "claim_won", plaza))
        elif not hold.contested and control < c.contest_below_bp:
            new = replace(new, contested=True)
            logs.append(log_item(state.turn, "plaza_contested", plaza))
        elif hold.contested and control >= c.contest_clear_bp:
            new = replace(new, contested=False)
            logs.append(log_item(state.turn, "plaza_secure", plaza))
        terr = terr.put(new)
    state = state.with_sub(terr)
    entries, terr = _post(state, data, terr, paid)
    return TerritoryMonth(state.with_sub(terr), entries, tuple(logs))


def _post(
    state: CoreState, data: GameData, terr: Territory, paid: Mapping[int, tuple[int, int]]
) -> tuple[tuple[LedgerEntry, ...], Territory]:
    """Tax (through `PlazaTaxes` and `gather_work`), then the upkeep and patronage paid
    (PL-M10c: `gate_spending`), per plaza."""
    entries: list[LedgerEntry] = []
    taxed = {i.key: i.value_cents for i in gather_work(state, (PlazaTaxes(data),), PLAYER_ORG_ID)}
    for hold in terr.holds:
        plaza = plaza_by_id(data, hold.plaza_id)
        assert plaza is not None
        tax = taxed.get(hold.plaza_id, 0)
        if tax > 0:
            entries.append(_entry(state.turn, "Plaza tax", DIRTY_CASH, PLAZA_TAX, tax, plaza))
        up, pat = paid.get(hold.plaza_id, (hold.upkeep_cents, hold.patronage_cents))
        if up > 0:
            entries.append(_entry(state.turn, "Plaza upkeep", PLAZA_UPKEEP, DIRTY_CASH, up, plaza))
        if pat > 0:
            entries.append(_entry(state.turn, "Patronage", PATRONAGE, DIRTY_CASH, pat, plaza))
        terr = terr.put(replace(hold, yield_cents=tax))
    return tuple(entries), terr


# --- a claim's months to held --------------------------------------------------------------


def months_to_held(
    control_bp: int, target_bp: int, terms: TerritoryBalance
) -> tuple[int | None, int | None]:
    """A claim's months-to-held estimate as a range (Reece's amendment): the months the drift
    takes to reach the clearing threshold at this target, with the noise held at +1 sd a
    month (the low end) and -1 sd (the high end). None at an end that does not get there
    within `estimate_months`; (None, None) when even the low end does not."""
    c = terms.control

    def months(offset: int) -> int | None:
        control = control_bp
        for month in range(1, terms.estimate_months + 1):
            control = _clamp(control + drift(control, target_bp, c.drift_bp) + offset)
            if control >= c.contest_clear_bp:
                return month
        return None

    if control_bp >= c.contest_clear_bp:
        return 1, 1
    return months(c.noise_sd_bp), months(-c.noise_sd_bp)


# --- KPIs ---------------------------------------------------------------------------------

PLAZAS_HELD_KPI = "plazas_held"
PLAZAS_CONTESTED_KPI = "plazas_contested"
MEAN_CONTROL_KPI = "mean_control_pct"
PLAZA_TAX_KPI = "plaza_tax_cents"


class TerritoryKpis:
    """A `KpiProvider` (sim-core interfaces): plazas held (claims not counted), held plazas
    contested, mean control of held plazas in whole percent (None with none held), and the
    month's plaza tax."""

    key = "territory"

    def kpis(self, state: CoreState, entity_id: int) -> Mapping[str, KpiValue]:
        held = [h for h in state.sub(Territory).holds if h.holder == entity_id and h.held]
        mean = round(sum(h.control_bp for h in held) / len(held) / 100) if held else None
        return {
            PLAZAS_HELD_KPI: len(held),
            PLAZAS_CONTESTED_KPI: sum(1 for h in held if h.contested),
            MEAN_CONTROL_KPI: mean,
            PLAZA_TAX_KPI: sum(h.yield_cents for h in held),
        }


# --- helpers for views ------------------------------------------------------------------


def pct(bp: int) -> int:
    """Basis points shown as a whole number 0-100."""
    return math.floor(bp / 100 + 0.5)
