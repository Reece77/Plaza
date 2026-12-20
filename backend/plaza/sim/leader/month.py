"""The leader phase (PL-M18; ADR PL-0021): the leader's life, the family's month and the
leader's death, after the council in the `checks` slot. Ported as PATTERN from Partner Track
`backend/ptk/sim/founder/phase.py` at `0bf57f6`.

The order each month: the record is started (New game, an old save, or a new leader after a
capture); the lifestyle and protection are paid from the leader's account; the persona drifts
and takes the month's sources, and its effects apply; the family's month runs (setting "none":
nothing); the month's stress sources and reliefs are added to the leader's strain and burnout
is applied; the warning state is updated; next month's energy is set; then, in January, death
of age is drawn, and in a warning month death at very high personal heat. A death calls the
council's succession (`council.leader_lost`, with eligible heirs as candidates).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.kernel.ledger import LedgerBalances, LedgerEntry, apply_entries
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.people.models import Person
from simcore.state import CoreState

from plaza.sim.books import chart
from plaza.sim.council import clamp_confidence, leader_lost, log_item, month_of, year_of
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.effects import add_to_record
from plaza.sim.family.heirs import heir_bonus
from plaza.sim.family.month import family_month
from plaza.sim.family.state import Family
from plaza.sim.heat_state import Heat
from plaza.sim.leader.config import TRAITS
from plaza.sim.leader.mortality import age_years, dies_at_risk, dies_of_age
from plaza.sim.leader.persona import effect_sizes, inherit, persona_month
from plaza.sim.leader.state import NEVER, Ending, Leader, LeaderLife
from plaza.sim.leader.stress import (
    StressInputs,
    apply_stress,
    case_against,
    in_war,
    personal_band,
    stress_parts,
)
from plaza.sim.leader.wealth import estate_out_entry, pay_costs
from plaza.sim.members import Members
from plaza.sim.structure import player_person
from plaza.sim.territory_state import Territory

BP: Final = 10_000  # tunable-exempt: basis points in one
JANUARY: Final = 1  # tunable-exempt: the month death of age is drawn
HEAT_SOURCE: Final = "spending"  # the leader's own heat part a reckless persona adds to


@dataclass(frozen=True, slots=True)
class LeaderMonth:
    state: CoreState
    entries: tuple[LedgerEntry, ...] = ()
    log: tuple[LogItem, ...] = ()


def energy_budget(data: GameData, person: Person | None) -> int:
    """The month's energy: `leader.energy.per_month`, less `burnout_cut_bp` while burnt out."""
    eb = data.balance.leader.energy
    if person is not None and person.burnt_out:
        return eb.per_month * (BP - eb.burnout_cut_bp) // BP
    return eb.per_month


def life_share(state: CoreState, data: GameData, person_id: int) -> float:
    """The share the leader's own work counts for this month (1.0 as a rule): less while burnt
    out and while gone to ground."""
    share = 1.0
    person = state.sub(Members).person(person_id)
    if person is not None and person.burnt_out:
        share *= data.balance.leader.burnout_share_bp / BP
    life = state.sub(Leader).life(person_id)
    if life is not None and life.ground_until > state.turn:
        share *= data.balance.leader.risk.ground_share_bp / BP
    return share


def new_life(
    data: GameData, person_id: int, turn: int, lean: str = "", family_time: int = 0
) -> LeaderLife:
    lb = data.balance.leader
    pb = lb.persona
    life = LeaderLife(
        person_id=person_id,
        since_turn=turn,
        lean=lean,
        family_time=family_time,
        lifestyle=lb.default_lifestyle,
        protection=lb.default_protection,
    )
    for t in TRAITS:
        life = life.with_trait(t, pb.lean if t == lean else pb.start)
    return replace(life, energy_left=lb.energy.per_month - family_time)


def start_leader(
    state: CoreState, data: GameData, lean: str = "", family_time: int = 0
) -> CoreState:
    """New game (or the first month of an older save): the player's leader's record and the
    first generation."""
    pid = player_person(state)
    life = new_life(data, pid, state.turn, lean, family_time)
    leader = Leader(lives=(life,), started=True).open_generation(pid, state.turn)
    return state.with_sub(replace(leader, length=state.sub(Leader).length))


def _ended_how(state: CoreState, person_id: int) -> Ending:
    members = state.sub(Members)
    e = next((x for x in members.employments if x.person_id == person_id), None)
    reason = None if e is None else e.end_reason
    if reason == "death":
        return "death"
    if reason == "capture":
        return "capture"
    return "deposed"


def ensure_leader(state: CoreState, data: GameData) -> CoreState:
    """The record exists, and follows the person the player plays (after a capture, PL-M5b's
    succession repoints the chart's root: the old term closes and the successor's opens)."""
    leader = state.sub(Leader)
    if not leader.started:
        return start_leader(state, data)
    pid = player_person(state)
    current = leader.current_generation()
    if current is not None and current.person_id == pid and leader.life(pid) is not None:
        return state
    return handover(state, data, how=None)


def handover(state: CoreState, data: GameData, how: Ending | None) -> CoreState:
    """Close the last leader's term and open the player's new leader's (after a succession).
    An heir successor inherits a share of the persona and heads the family."""
    leader = state.sub(Leader)
    pid = player_person(state)
    current = leader.current_generation()
    old = None if current is None else leader.life(current.person_id)
    fam = state.sub(Family)
    is_heir = fam.active and fam.by_person(pid) is not None
    if current is not None and old is not None:
        ended = _ended_how(state, old.person_id) if how is None else how
        leader = leader.put_life(replace(old, until_turn=state.turn, ended=ended))
        leader = leader.close_generation(state.turn, ended)
    life = new_life(data, pid, state.turn)
    if is_heir and old is not None:
        life = inherit(data, old, life)
    leader = leader.put_life(life).open_generation(pid, state.turn, heir=is_heir)
    state = state.with_sub(leader)
    if fam.active and fam.head_id != pid:
        if is_heir:
            state = state.with_sub(_family_under_heir(fam, pid))
            partner_time = data.balance.leader.energy.family_time_default
            has_partner = state.sub(Family).partner() is not None
            ftime = partner_time if has_partner else 0
            life = replace(life, family_time=ftime, energy_left=life.energy_left - ftime)
            state = state.with_sub(state.sub(Leader).put_life(life))
        else:
            state = state.with_sub(replace(fam, ended_turn=state.turn))
    return state


def _family_under_heir(fam: Family, heir_id: int) -> Family:
    """The heir heads the family (TST formulas.md 45.5): the late leader's partner is kept as
    such; the heir's siblings stay heirs of the family."""
    relatives = tuple(
        replace(r, relation="late_partner") if r.relation == "partner" else r for r in fam.relatives
    )
    return replace(fam, head_id=heir_id, relatives=relatives, low_months=0)


def _persona_effects(state: CoreState, data: GameData, life: LeaderLife) -> CoreState:
    """The persona's effects at threshold, as nudges on shown quantities."""
    sizes = effect_sizes(data, life)
    if not sizes:
        return state
    points = sizes.get("confidence", 0.0)
    council = state.sub(Council)
    if points and council.holders:
        holders = tuple(
            replace(h, confidence=clamp_confidence(h.confidence + points)) if h.seated else h
            for h in council.holders
        )
        state = state.with_sub(replace(council, holders=holders))
    control = round(sizes.get("control", 0.0))
    terr = state.sub(Territory)
    if control and terr.holds:
        holds = tuple(
            replace(h, control_bp=max(0, min(BP, h.control_bp + control))) if not h.claim else h
            for h in terr.holds
        )
        state = state.with_sub(replace(terr, holds=holds))
    heat_bp = round(sizes.get("heat", 0.0))
    heat = state.sub(Heat)
    record = heat.record("person", life.person_id)
    if heat_bp and record is not None:
        state = state.with_sub(heat.put(add_to_record(record, HEAT_SOURCE, heat_bp)))
    return state


def _warning(state: CoreState, data: GameData, life: LeaderLife) -> LeaderLife:
    """The leader is warned while their own heat is at the risk band and the organisation is
    at war (shown); the count runs while the warning lasts."""
    warned = personal_band(state, data, life.person_id) >= data.balance.leader.risk.band
    if warned and in_war(state):
        return replace(life, warning_months=life.warning_months + 1)
    return replace(life, warning_months=0)


def leader_month(
    state: CoreState, rng: RngFactory, data: GameData, balances: LedgerBalances
) -> LeaderMonth:
    state = ensure_leader(state, data)
    pid = player_person(state)
    members = state.sub(Members)
    person = members.person(pid)
    life = state.sub(Leader).life(pid)
    if person is None or life is None:
        return LeaderMonth(state)
    turn = state.turn
    entries: list[LedgerEntry] = []
    items: list[LogItem] = []
    paid = pay_costs(turn, data, life, balances)
    life = paid.life
    entries += paid.entries
    items += paid.log
    running = apply_entries(balances, paid.entries, chart(data)) if paid.entries else balances
    life = persona_month(state, data, life)
    state = _persona_effects(state, data, life)
    budget = energy_budget(data, person)
    used = max(0, budget - life.energy_left)
    fm = family_month(
        state,
        rng,
        data,
        running,
        life,
        person,
        at_war=in_war(state),
        case_on=case_against(state, pid),
    )
    state, life = fm.state, fm.life
    entries += fm.entries
    items += fm.log
    style = data.leader.lifestyle(life.lifestyle)
    inputs = StressInputs(
        energy_used=used,
        energy_budget=budget,
        family_time=life.family_time,
        has_partner=state.sub(Family).active and state.sub(Family).partner() is not None,
        lifestyle_stress=style.stress,
        rested=life.rest_turn == turn,
        extra=tuple(fm.stress),
    )
    parts = stress_parts(state, data, pid, inputs)
    before = person.strain
    person = apply_stress(person, turn, data, parts)
    state = _put_person(state, person)
    life = replace(life, stress_parts=parts, stress_before=before, stress_after=person.strain)
    # a burnout the player has not been told of (sim-core's people phase may have started it
    # earlier this month; `burnout_seen` keeps its start turn)
    since = person.burnout_since
    if since is not None and life.burnout_seen != since:
        items.append(log_item(turn, "leader_burnout", "leader", pid))
        life = replace(life, burnout_seen=since, burnout_answered=False)
    life = _warning(state, data, life)
    if life.warning_months == 1:
        items.append(log_item(turn, "leader_warned", "leader", pid))
    ftime = life.family_time if inputs.has_partner else 0
    life = replace(life, energy_left=max(0, energy_budget(data, person) - ftime))
    state = state.with_sub(state.sub(Leader).put_life(life))
    died = False
    cause = ""
    has_partner = inputs.has_partner
    if month_of(state) == JANUARY:
        age = age_years(turn, person.birth_turn)
        died = dies_of_age(rng, turn, year_of(state), data, life, age, person.strain, has_partner)
        cause = "age"
    if not died and life.warning_months:
        died = dies_at_risk(rng, turn, data, life)
        cause = "conflict"
    if died:
        now = apply_entries(balances, entries, chart(data))
        state, more_entries, more = leader_dies(state, data, now, cause)
        entries += more_entries
        items += more
    return LeaderMonth(state, tuple(entries), tuple(items))


def _put_person(state: CoreState, person: Person) -> CoreState:
    members = state.sub(Members)
    people = tuple(person if p.id == person.id else p for p in members.people)
    return state.with_sub(replace(members, people=people))


def leader_dies(
    state: CoreState, data: GameData, balances: LedgerBalances, cause: str
) -> tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]:
    """One outcome line, then the council's succession with eligible heirs; the estate passes
    to an heir successor and otherwise leaves the game."""
    from plaza.sim.cases import repoint_root

    pid = player_person(state)
    items: list[LogItem] = [log_item(state.turn, "leader_died", "leader", pid, cause=cause)]
    bonus = heir_bonus(state, data, pid)
    state, logs = leader_lost(state, data, "death", pid, heirs=bonus)
    items += logs
    state = repoint_root(state)
    entries: tuple[LedgerEntry, ...] = ()
    if state.meta.status != "active":
        leader = state.sub(Leader)
        life = leader.life(pid)
        if life is not None:
            leader = leader.put_life(replace(life, until_turn=state.turn, ended="death"))
        state = state.with_sub(leader.close_generation(state.turn, "death"))
        return state, entries, tuple(items)
    successor = player_person(state)
    fam = state.sub(Family)
    heir = fam.active and fam.by_person(successor) is not None
    if not heir:
        entries = estate_out_entry(state.turn, balances)
    state = handover(state, data, how="death")
    if heir:
        items.append(log_item(state.turn, "estate_to_heir", "leader", successor))
    return state, entries, tuple(items)


__all__ = ["NEVER", "LeaderMonth", "ensure_leader", "leader_month", "start_leader"]
