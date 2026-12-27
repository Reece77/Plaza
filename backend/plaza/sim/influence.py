"""Influence and corruption (PL-M16; ADR PL-0016; spec 13.5): the organisation's reach, an
abstract level 0-5 in each plaza where it is present, for each of four institution types
(`influence.yaml`). Reach is the organisation's quantity in a plaza; no institution, official
or office acts (PL-0008 section 3).

Two phases (the brief's decision 2, so spending order holds):

- `influence` (the `decisions` slot, after `harm_levels`): the political cycle's and the
  enforcement shocks' resets; each line's two draws on row 44 `influence`, key
  `(plaza_id, institution_index)`, turn then expose, in (plaza, institution) order; an exposed
  line's loss and what the agency gains; the intel turned lines give; then the month's relief
  table from the levels held, through `INFLUENCE_EFFECTS`. The odds read that table
  (`plaza.sim.influence_relief`).
- `influence_costs` (the `world` slot, after `territory`): each line's cost, gated on the
  dirty cash left after plaza spending and posted to `D5300_protection`; then build or decay.
  What is paid this month takes effect from next month.

A line with no points that has not turned draws nothing, and with no line at all both phases
return their input unchanged: a game that buys no reach is the game without PL-M16.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.interfaces import Effect
from simcore.kernel.ledger import LedgerEntry, LedgerLine
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState
from simcore.turn import TurnContext

from plaza.sim.data_models import GameData
from plaza.sim.influence_data import BP, InfluenceBalance
from plaza.sim.influence_effects import ODDS_RELIEF, REACH_CHANGE, influence_effects
from plaza.sim.influence_relief import route_plaza_ids, venue
from plaza.sim.influence_state import NEVER, Exposure, Influence, ReachLine
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply import log_item
from plaza.sim.world_data import Plaza

PROTECTION: Final = "D5300_protection"  # the dirty book's cost account (PL-M3a question 6)
PLAZA_DIM: Final = "plaza"  # the ledger dimension naming a plaza by key (as territory's)
CYCLE_INSTITUTIONS: Final = ("politics", "courts")  # data order of the cycle's reset lines
SHOCK_INSTITUTIONS: Final = ("police", "customs")


# --- where reach may be bought ----------------------------------------------------------------


def plaza_of(data: GameData, plaza_id: int) -> Plaza | None:
    return next((p for p in data.plazas.plazas if p.id == plaza_id), None)


def eligible_plazas(state: CoreState, data: GameData) -> frozenset[int]:
    """Plazas held or claimed, on the path of an open route, or the arrival plaza of an import
    in transit or of import stock waiting."""
    from plaza.sim.imports_state import Imports
    from plaza.sim.logistics_state import Logistics
    from plaza.sim.territory_state import Territory

    out = {h.plaza_id for h in state.sub(Territory).holds}
    for r in state.sub(Logistics).routes:
        out |= set(route_plaza_ids(data, r.route_id))
    imp = state.sub(Imports)
    out |= {c.plaza_id for c in imp.in_transit}
    out |= {s.plaza_id for s in imp.stock if s.lots > 0}
    return frozenset(out)


def institutions_at(data: GameData, plaza: Plaza) -> tuple[str, ...]:
    return tuple(i.key for i in data.influence.institutions if plaza.kind in i.kinds)


def cost_cents(data: GameData, plaza: Plaza, institution: str, target: int) -> int:
    """A month's cost: target level x the institution's base x the plaza's trade."""
    base = data.balance.influence.cost_cents[institution]
    return target * base * plaza.trade_bp // BP


def level_of(data: GameData, line: ReachLine) -> int:
    return data.balance.influence.level_of(line.points)


def _order(data: GameData, line: ReachLine) -> tuple[int, int]:
    return (line.plaza_id, data.influence.index_of(line.institution))


# --- resets (ADR PL-0016 section 3) ----------------------------------------------------------


def cycle_turns_over(state: CoreState, data: GameData) -> bool:
    """January of the agency's cycle year 0 (2009, 2013, ... 2033)."""
    from plaza.sim.agency import cycle_year, ym_of

    year, month = ym_of(state)
    return month == 1 and cycle_year(data, year) == 0


def shock_this_month(state: CoreState, data: GameData, rng: RngFactory) -> bool:
    """An entry dated this month, dated or generated, that the agency answers with pressure
    at or above the line."""
    from plaza.sim import world
    from plaza.sim.agency import agency_def, ym_of

    line = data.balance.influence.reset.shock_pressure_line_bp
    now = ym_of(state)
    for response in agency_def(data).responses:
        shock = data.policy_shocks.shock(response.shock)
        if shock is not None and tuple(shock.ym) == now and response.pressure_bp >= line:
            return True
    if data.is_abroad:  # PL-M14b: the generated entries are the FND's
        return False
    return any(
        e.ym == now and e.pressure_bp >= line
        for e in world.entries_due(rng, data, state.meta.start_ym, now)
    )


def resets(
    state: CoreState, data: GameData, rng: RngFactory
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """Each line resets with the cycle and the shocks of the agency whose ground it is on
    (PL-M20: Europe's agency has its own of both)."""
    from plaza.sim.abroad import on_ground

    terms = data.balance.influence.reset
    inf = state.sub(Influence)
    logs: list[LogItem] = []
    cycle = shock = False
    shares: dict[tuple[bool, str], int] = {}  # by (Europe's ground, institution)
    held = [
        (on_ground(state, data, ln.plaza_id)[1], ln.institution) for ln in inf.lines if ln.points
    ]
    for theirs in {d.is_abroad: d for d, _k in held}.values():
        holding = {k for d, k in held if d.is_abroad == theirs.is_abroad}
        if holding & set(terms.cycle) and cycle_turns_over(state, theirs):
            cycle = True
            shares.update({(theirs.is_abroad, k): v for k, v in terms.cycle.items()})
        if holding & set(terms.shock) and shock_this_month(state, theirs, rng):
            shock = True
            for k, v in terms.shock.items():
                where = (theirs.is_abroad, k)
                shares[where] = max(shares.get(where, 0), v)
    if not shares:
        return state, ()
    effects: list[Effect] = []
    hit: dict[str, int] = {}
    for ln in sorted(inf.lines, key=lambda x: _order(data, x)):
        there = on_ground(state, data, ln.plaza_id)[1].is_abroad
        share = shares.get((there, ln.institution), 0)
        loss = ln.points * share // BP
        if loss > 0:
            effects.append(
                Effect.of(REACH_CHANGE, ln.plaza_id, institution=ln.institution, delta_bp=-loss)
            )
            hit[ln.institution] = hit.get(ln.institution, 0) + 1
    state = influence_effects(data).apply(state, effects)
    if cycle and any(hit.get(k) for k in terms.cycle):
        params = {k: hit.get(k, 0) for k in terms.cycle}
        logs.append(log_item(state.turn, "reach_cycle", "influence", 0, **params))
    if shock and any(hit.get(k) for k in terms.shock):
        params = {k: hit.get(k, 0) for k in terms.shock}
        logs.append(log_item(state.turn, "reach_shock", "influence", 0, **params))
    return state, tuple(logs)


# --- informant risk and exposure (ADR PL-0016 section 4) ---------------------------------------


def turn_chance_bp(
    state: CoreState, data: GameData, plaza_id: int, institution: str, level: int
) -> int:
    """A month's chance a line in the plaza turns (hidden: reads the programmes of the agency
    whose ground it is, and the difficulty; the screen shows only its band, from visible
    inputs)."""
    from plaza.sim.abroad import on_ground
    from plaza.sim.agency import difficulty_terms

    t = data.balance.influence.turn
    programmes = on_ground(state, data, plaza_id)[0].level("informant_programmes")
    _budget, approach = difficulty_terms(state, data)
    raw = t.per_level_bp.get(institution, 0) * level * programmes // t.divisor
    return min(t.max_bp, raw * approach // BP)


def exposure_value_bp(terms: InfluenceBalance, institution: str, level: int) -> int:
    return level * terms.exposure.per_level_bp.get(institution, 0)


def expose_chance_bp(terms: InfluenceBalance, institution: str, level: int, namers: int) -> int:
    value = exposure_value_bp(terms, institution, level)
    return min(terms.exposure.max_bp, value * namers * terms.exposure.scale_bp // BP)


def namer_plazas(state: CoreState, data: GameData) -> dict[int, int]:
    """For each plaza, how many flipped members (active, not cut out) can name it under
    PL-0013's exposure: the plazas worked by themselves and whoever they can name."""
    from plaza.sim.agency_state import Enforcement
    from plaza.sim.members import Members
    from plaza.sim.state import CellLevels
    from plaza.sim.structure import known_by, org_view
    from plaza.sim.territory import plaza_of_members
    from plaza.sim.territory_state import Territory

    enf = state.sub(Enforcement)
    active = set(state.sub(Members).active_ids(PLAYER_ORG_ID))
    live = [
        i.person_id
        for i in enf.informants
        if i.person_id in active and i.person_id not in enf.cut_out
    ]
    if not live:
        return {}
    view = org_view(state)
    known = known_by(view, state.sub(CellLevels), data.org.default_level)
    where = plaza_of_members(state.sub(Territory), view)
    counts: dict[int, int] = {}
    for pid in live:
        circle = {pid} | set(known.get(pid, frozenset()))
        for plaza in {where[q] for q in circle if q in where}:
            counts[plaza] = counts.get(plaza, 0) + 1
    return counts


def draw_lines(
    state: CoreState, data: GameData, rng: RngFactory
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """Each line with points, or that has turned, draws turn then expose (the only call site of
    row 44). A line exposed is lost; the agency gains pressure, press and intel."""
    terms = data.balance.influence
    inf = state.sub(Influence)
    drawing = sorted(
        (ln for ln in inf.lines if ln.points > 0 or ln.turned), key=lambda x: _order(data, x)
    )
    if not drawing:
        return state, ()
    namers: dict[int, int] | None = None
    logs: list[LogItem] = []
    for ln in drawing:
        gen = rng.stream(
            state.turn, "influence", ln.plaza_id, data.influence.index_of(ln.institution)
        )
        u_turn, u_expose = float(gen.random()), float(gen.random())
        level = level_of(data, ln)
        turned = ln.turned
        if not turned and u_turn * BP < turn_chance_bp(
            state, data, ln.plaza_id, ln.institution, level
        ):
            turned = True
        if namers is None:
            namers = namer_plazas(state, data)
        count = namers.get(ln.plaza_id, 0) + (1 if turned else 0)
        if u_expose * BP < expose_chance_bp(terms, ln.institution, level, count):
            state, lines = _expose(state, data, replace(ln, turned=turned), level)
            logs += lines
        elif turned != ln.turned:
            state = state.with_sub(state.sub(Influence).put(replace(ln, turned=True)))
    return state, tuple(logs)


def _expose(
    state: CoreState, data: GameData, ln: ReachLine, level: int
) -> tuple[CoreState, list[LogItem]]:
    from plaza.sim.abroad import on_ground
    from plaza.sim.abroad_state import Abroad
    from plaza.sim.effects import heat_effect, heat_effects
    from plaza.sim.heat_state import PRESS_ID, Heat

    terms = data.balance.influence
    state = influence_effects(data).apply(
        state,
        [Effect.of(REACH_CHANGE, ln.plaza_id, institution=ln.institution, delta_bp=-ln.points)],
    )
    inf = state.sub(Influence)
    lost = replace(
        inf.line(ln.plaza_id, ln.institution) or ln,
        points=0,
        target=0,
        turned=False,
        since_turn=NEVER,
        cooldown_until=state.turn + terms.cooldown_months,
    )
    record = Exposure(state.turn, ln.plaza_id, ln.institution, level, ln.turned)
    state = state.with_sub(replace(inf.put(lost), exposures=(*inf.exposures, record)))
    ag, theirs = on_ground(state, data, ln.plaza_id)
    ag = replace(ag, pressure_bp=min(BP, ag.pressure_bp + terms.exposed.pressure_bp))
    state = state.with_sub(replace(state.sub(Abroad), agency=ag) if theirs.is_abroad else ag)
    if terms.exposed.press_bp > 0 and state.sub(Heat).record("press", PRESS_ID) is not None:
        press = heat_effect("press", PRESS_ID, "influence", terms.exposed.press_bp)
        state = heat_effects(data.balance.heat).apply(state, [press])
    state = _add_intel(state, data, (("organisation", PLAYER_ORG_ID),), terms.exposed.intel_bp)
    plaza = plaza_of(data, ln.plaza_id)
    inst = data.influence.institution(ln.institution)
    assert plaza is not None and inst is not None
    logs = [
        log_item(
            state.turn,
            "reach_exposed",
            "influence",
            ln.plaza_id,
            institution=inst.label,
            plaza=plaza.name,
            level=level,
        )
    ]
    if ln.turned:
        logs.append(log_item(state.turn, "reach_turned", "influence", ln.plaza_id))
    return state, logs


def _add_intel(
    state: CoreState, data: GameData, targets: tuple[tuple[str, int], ...], gain: int
) -> CoreState:
    from plaza.sim.agency_state import Enforcement

    if gain <= 0 or not targets:
        return state
    cap = data.balance.agency.informants.intel_max_bp
    enf = state.sub(Enforcement)
    for kind, target_id in targets:
        now = enf.intel_on(kind, target_id)
        if now < cap:
            enf = enf.put_intel(kind, target_id, min(cap, now + gain))
    return state.with_sub(enf)


def turned_intel(state: CoreState, data: GameData) -> CoreState:
    """Each turned line feeds the agency intel on the organisation and on every wanted target
    (an open case's, or a row of the year's table) venued in its plaza, under the cap."""
    from plaza.sim.abroad import target_rows
    from plaza.sim.agency_state import Enforcement

    turned = [ln for ln in state.sub(Influence).lines if ln.turned]
    if not turned:
        return state
    enf = state.sub(Enforcement)
    wanted = {(pc.kind, pc.target_id) for pc in enf.open_cases()}
    wanted |= {(t.kind, t.target_id) for t in target_rows(state)}
    wanted.add(("organisation", PLAYER_ORG_ID))
    gain = data.balance.influence.turn.intel_bp
    for ln in sorted(turned, key=lambda x: _order(data, x)):
        targets = []
        for kind, tid in sorted(wanted):
            if kind == "organisation":
                targets.append((kind, tid))
            elif kind == "route":
                if ln.plaza_id in route_plaza_ids(data, tid):
                    targets.append((kind, tid))
            elif kind != "rival" and venue(state, kind, tid) == ln.plaza_id:
                targets.append((kind, tid))
        state = _add_intel(state, data, tuple(targets), gain)
    return state


# --- the month's relief (ADR PL-0016 section 2) ----------------------------------------------


def relief_effects(state: CoreState, data: GameData) -> list[Effect]:
    terms = data.balance.influence
    out: list[Effect] = []
    for ln in sorted(state.sub(Influence).lines, key=lambda x: _order(data, x)):
        level = level_of(data, ln)
        inst = data.influence.institution(ln.institution)
        if level <= 0 or inst is None:
            continue
        for key in inst.lowers:
            bp = terms.relief[key].at(level)
            if bp > 0:
                out.append(Effect.of(ODDS_RELIEF, ln.plaza_id, key=key, bp=bp))
    return out


def set_relief(state: CoreState, data: GameData) -> CoreState:
    inf = state.sub(Influence)
    state = state.with_sub(replace(inf, relief=()))
    return influence_effects(data).apply(state, relief_effects(state, data))


# --- the phases -------------------------------------------------------------------------------


def influence_month(
    state: CoreState, rng: RngFactory, data: GameData
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """The `influence` phase's body (the module docstring's order)."""
    inf = state.sub(Influence)
    if not inf.lines and not inf.relief:
        return state, ()
    state, reset_logs = resets(state, data, rng)
    state, drawn_logs = draw_lines(state, data, rng)
    state = turned_intel(state, data)
    state = set_relief(state, data)
    return state, (*reset_logs, *drawn_logs)


def influence_phase(ctx: TurnContext) -> TurnContext:
    data = ctx.data
    assert isinstance(data, GameData)
    state, logs = influence_month(ctx.state, ctx.rng, data)
    if state is ctx.state:
        return ctx
    return ctx.with_state(state).log(*logs)


def _entry(turn: int, plaza: Plaza, amount: int) -> LedgerEntry:
    from plaza.sim.books import DIRTY, DIRTY_CASH

    dims = ((PLAZA_DIM, plaza.key),)
    return LedgerEntry(
        turn,
        PLAYER_ORG_ID,
        "Reach",
        (LedgerLine(PROTECTION, amount, dims=dims), LedgerLine(DIRTY_CASH, -amount, dims=dims)),
        book=DIRTY,
    )


@dataclass(frozen=True, slots=True)
class CostsMonth:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def costs_month(state: CoreState, data: GameData, cash: int | None) -> CostsMonth:
    """Each line's cost in (plaza, institution) order, paid while dirty cash covers it; then
    build toward the target if paid in full, else decay (to the target, or to 0 unpaid)."""
    from plaza.sim.books_state import Books, Unpaid
    from plaza.sim.unpaid import record_unpaid

    inf = state.sub(Influence)
    had_unpaid = any(u.kind == "influence" for u in state.sub(Books).unpaid)
    if not inf.lines and not had_unpaid:
        return CostsMonth(state, (), ())
    terms = data.balance.influence
    eligible = eligible_plazas(state, data) if inf.lines else frozenset()
    effects: list[Effect] = []
    by_plaza: dict[int, int] = {}
    unpaid_by_plaza: dict[int, int] = {}
    lines: list[ReachLine] = []
    for ln in sorted(inf.lines, key=lambda x: _order(data, x)):
        plaza = plaza_of(data, ln.plaza_id)
        assert plaza is not None
        owed = (
            cost_cents(data, plaza, ln.institution, ln.target)
            if ln.plaza_id in eligible and not ln.cooling(state.turn)
            else 0
        )
        paid = owed if cash is None else min(owed, max(0, cash))
        if cash is not None:
            cash -= paid
        if paid:
            by_plaza[ln.plaza_id] = by_plaza.get(ln.plaza_id, 0) + paid
        if owed - paid:
            unpaid_by_plaza[ln.plaza_id] = unpaid_by_plaza.get(ln.plaza_id, 0) + owed - paid
        goal = ln.target * terms.points_per_level
        full = owed > 0 and paid == owed
        if full and ln.points < goal:
            delta = min(terms.build_bp, goal - ln.points)
        elif ln.points > goal or (not full and ln.points > 0):
            floor = goal if full else 0
            delta = -min(terms.decay_bp, ln.points - floor)
        else:
            delta = 0
        if delta:
            effects.append(
                Effect.of(REACH_CHANGE, ln.plaza_id, institution=ln.institution, delta_bp=delta)
            )
        cooldown = ln.cooldown_until if ln.cooling(state.turn) else NEVER
        lines.append(
            replace(ln, paid_cents=paid, unpaid_cents=owed - paid, cooldown_until=cooldown)
        )
    for ln in lines:
        state = state.with_sub(state.sub(Influence).put(ln))
    state = influence_effects(data).apply(state, effects)
    state = _drop_lapsed(state)
    entries = tuple(
        _entry(state.turn, p, by_plaza[pid])
        for pid in sorted(by_plaza)
        if (p := plaza_of(data, pid)) is not None
    )
    logs: tuple[LogItem, ...] = ()
    if cash is not None:
        unpaid = tuple(
            Unpaid("influence", pid, state.turn, cents)
            for pid, cents in sorted(unpaid_by_plaza.items())
        )
        state, logs = record_unpaid(state, ("influence",), unpaid)
    return CostsMonth(state, entries, logs)


def _drop_lapsed(state: CoreState) -> CoreState:
    """A turned line that has lapsed to no points with no target is dropped unrevealed (the
    brief's decision 3); idle lines go (`Influence.put`)."""
    inf = state.sub(Influence)
    for ln in inf.lines:
        if ln.points == 0 and ln.target == 0 and (ln.turned or ln.idle):
            inf = inf.put(replace(ln, turned=False))
    return state.with_sub(inf)


def influence_costs_phase(ctx: TurnContext) -> TurnContext:
    from plaza.sim.books_month import dirty_cash_of

    data = ctx.data
    assert isinstance(data, GameData)
    out = costs_month(ctx.state, data, dirty_cash_of(ctx.balances))
    if out.state is ctx.state:
        return ctx
    return ctx.with_state(out.state).post(*out.entries).log(*out.log)
