"""The family's setup and month (PL-M18 sub-task 8; ADR PL-0021 section 6). Ported as PATTERN
from Partner Track `backend/ptk/sim/family/life.py` and `bond.py` at `0bf57f6` and Tech Startup
Tycoon `docs/formulas.md` 45.1-45.2, cut to adults.

Content rules (PL-0008; PL-M18 rules 2 and 3): pressure is reported only as its effect on the
leader and the organisation; no line names, counts or mentions a minor. A birth writes nothing.
A child first appears in the month they come of age, as an adult heir.

With the setting "none" (the default) nothing here runs: no draw, no read, no write.

Draws: stream `family`, one call site (`family_draw`), keyed `(head_id, kind, n)`: kind 0 the
month (`n` the turn), kind 1 an heir's record (`n` the relative's index), kind 2 New game.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Final

import numpy as np
from simcore.kernel.calendar import MONTHS_PER_YEAR
from simcore.kernel.ledger import LedgerBalances, LedgerEntry
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.people.generator import generate_person
from simcore.people.models import Person
from simcore.people.reveal import new_reveal_state
from simcore.state import CoreState

from plaza.sim.council import clamp_confidence, log_item
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.family.state import NEVER, Family, Relative
from plaza.sim.leader.state import LeaderLife, StressPart
from plaza.sim.leader.wealth import separation_entry
from plaza.sim.seizure import seize
from plaza.sim.state import PLAYER_ORG_ID

BP: Final = 10_000  # tunable-exempt: basis points in one
BOND_MAX: Final = 100.0  # tunable-exempt: the relationship runs 0-100
MONTH: Final = 0  # tunable-exempt: the key's second element for the family's month
HEIR: Final = 1  # tunable-exempt: ... for an heir's record
SETUP: Final = 2  # tunable-exempt: ... for New game


def family_draw(rng: RngFactory, turn: int, head_id: int, kind: int, n: int) -> np.random.Generator:
    """The stream's one call site (TST ADR-0013)."""
    return rng.stream(turn, "family", head_id, kind, n)


def age_of(turn: int, birth_turn: int) -> int:
    return (turn - birth_turn) // MONTHS_PER_YEAR


def _name(gen: np.random.Generator, data: GameData) -> str:
    pool = data.names.names[data.balance.members.name_pool]
    return str(pool.first[int(gen.integers(len(pool.first)))])


def _partner(gen: np.random.Generator, data: GameData, leader: Person, turn: int) -> Relative:
    fb = data.balance.family
    age = age_of(turn, leader.birth_turn) + float(gen.normal(0.0, fb.partner_age_sd))
    months = max(fb.partner_min_age * MONTHS_PER_YEAR, round(age * MONTHS_PER_YEAR))
    return Relative(
        index=0,
        relation="partner",
        birth_turn=turn - months,
        parent_id=0,
        first_name=_name(gen, data),
        last_name=leader.last_name,
        since_turn=turn,
    )


def start_family(
    rng: RngFactory, turn: int, data: GameData, leader: Person, setting: str
) -> Family:
    """New game's family (setting none: the empty record, and no draw)."""
    if setting == "none":
        return Family()
    fb = data.balance.family
    gen = family_draw(rng, turn, leader.id, SETUP, 0)
    fam = Family(setting=setting, head_id=leader.id, relationship=fb.bond.start)
    fam = fam.add(_partner(gen, data, leader, turn))
    if setting == "partner_children":
        oldest = max(0, age_of(turn, leader.birth_turn) - fb.child_gap_years)
        count = int(gen.integers(fb.start_children.lo, fb.start_children.hi + 1))
        if oldest < 1:
            count = 0
        for _ in range(count):
            months = int(gen.integers(0, oldest * MONTHS_PER_YEAR))
            child = Relative(
                index=0, relation="child", birth_turn=turn - months, parent_id=leader.id
            )
            fam = fam.add(child)
    return fam


# --- the month -------------------------------------------------------------------------------


@dataclass(slots=True)
class FamilyMonth:
    state: CoreState
    life: LeaderLife
    entries: list[LedgerEntry] = field(default_factory=list)
    log: list[LogItem] = field(default_factory=list)
    stress: list[StressPart] = field(default_factory=list)


def bond_step(data: GameData, family_time: int, burnt_out: bool) -> float:
    """The relationship's change before pressure (TST formulas.md 45.2)."""
    bond = data.balance.family.bond
    step = bond.step * (family_time - bond.neutral_time) / bond.neutral_time
    step = max(-bond.step, min(bond.step, step))
    return step - (bond.burnout if burnt_out else 0.0)


def _heir_person(
    rng: RngFactory, turn: int, data: GameData, fam: Family, child: Relative, head: Person
) -> Person:
    hb = data.balance.family.heir
    people = data.people
    drawn = generate_person(
        family_draw(rng, turn, fam.head_id, HEIR, child.index),
        people,
        data.balance,
        turn,
        people.role(hb.role),
        hb.rank,
        person_id=child.placeholder_id,
        city=data.balance.regions.home,
        name_pool=data.balance.members.name_pool,
        home_area=data.balance.territory.start_plaza,
    )
    return replace(drawn, birth_turn=child.birth_turn, last_name=head.last_name)


def _pressure_scale(data: GameData, life: LeaderLife) -> float:
    return data.leader.protection(life.protection).pressure_bp / BP


def family_month(
    state: CoreState,
    rng: RngFactory,
    data: GameData,
    balances: LedgerBalances,
    life: LeaderLife,
    head: Person,
    *,
    at_war: bool,
    case_on: bool,
) -> FamilyMonth:
    """One month of the family under its head (the leader the player plays)."""
    out = FamilyMonth(state=state, life=life)
    fam = state.sub(Family)
    if not fam.active or fam.head_id != head.id:
        return out
    fb = data.balance.family
    turn = state.turn
    gen = family_draw(rng, turn, fam.head_id, MONTH, turn)
    u_rival, u_trace, u_meet, u_birth = (float(x) for x in gen.random(4))
    scale = _pressure_scale(data, life)
    partner = fam.partner()
    exposed = partner is not None or bool(fam.adult_heirs())
    relationship = fam.relationship
    if partner is not None:
        relationship += bond_step(data, life.family_time, head.burnt_out)
    # rivals at war with the organisation press through the family: effects only
    rp = fb.rival_pressure
    if exposed and at_war and u_rival * BP < rp.chance_bp:
        out.stress.append(StressPart("family_pressure", rp.stress * scale))
        if partner is not None:
            relationship -= rp.relationship * scale
        out.state = _holders_shaken(out.state, rp.confidence * scale)
        fam = replace(fam, pressure_months=fam.pressure_months + 1)
        out.log.append(log_item(turn, "family_rival_pressure", "leader", head.id))
    # the agency traces accounts held in the family's name: a share of the leader's account
    at = fb.agency_trace
    if exposed and case_on and u_trace * BP < at.chance_bp:
        from plaza.sim.fronts import LEADER_ACCOUNT, balance_of

        share = round(at.share_bp * scale)
        amount = max(0, balance_of(balances, LEADER_ACCOUNT)) * share // BP
        if amount > 0:
            out.state = out.state.with_sub(fam)
            taken = seize(out.state, balances, "leader_account", 0, amount, data)
            out.state = taken.state
            fam = out.state.sub(Family)
            out.entries.extend(taken.entries)
            out.log.append(
                log_item(turn, "family_agency_trace", "leader", head.id, amount=taken.seized)
            )
        fam = replace(fam, traced_turn=turn)
    if partner is not None:
        relationship = max(0.0, min(BOND_MAX, relationship))
        low = fam.low_months + 1 if relationship < fb.separation.below else 0
        fam = replace(fam, relationship=relationship, low_months=low)
        if low >= fb.separation.months:
            fam = fam.put(replace(partner, relation="former_partner", left_turn=turn))
            fam = replace(fam, low_months=0, relationship=0.0)
            out.entries.extend(separation_entry(turn, data, balances))
            out.log.append(log_item(turn, "family_partner_left", "leader", head.id))
            out.life = replace(out.life, family_time=0)
            partner = None
    age = age_of(turn, head.birth_turn)
    if (
        partner is None
        and fb.meet_ages.lo <= age <= fb.meet_ages.hi
        and head.strain < fb.meet_stress_max
        and u_meet * BP * MONTHS_PER_YEAR < fb.meet_rate_bp
    ):
        met = _partner(gen, data, head, turn)
        fam = replace(fam.add(met), relationship=fb.bond.start, low_months=0)
        default_time = data.balance.leader.energy.family_time_default
        out.life = replace(out.life, family_time=default_time)
        out.log.append(
            log_item(turn, "family_partner_met", "leader", head.id, partner=met.first_name)
        )
        partner = fam.partner()
    if (
        partner is not None
        and partner.since_turn < turn
        and age_of(turn, partner.birth_turn) < fb.birth_partner_max_age
        and len(fam.children()) < fb.max_children
        and u_birth * BP * MONTHS_PER_YEAR < fb.birth_rate_bp
    ):
        fam = fam.add(Relative(index=0, relation="child", birth_turn=turn, parent_id=head.id))
    fam, items = _coming_of_age(rng, turn, data, fam, head)
    out.log.extend(items)
    out.state = out.state.with_sub(fam)
    return out


def _coming_of_age(
    rng: RngFactory, turn: int, data: GameData, fam: Family, head: Person
) -> tuple[Family, list[LogItem]]:
    """Children who reach `adult_age` this month appear as adult heirs; adult heirs not brought
    in within `own_way_months` go their own way."""
    fb = data.balance.family
    items: list[LogItem] = []
    for child in fam.children():
        if not child.adult and age_of(turn, child.birth_turn) >= fb.adult_age:
            person = _heir_person(rng, turn, data, fam, child, head)
            reveal = new_reveal_state(
                observer_id=PLAYER_ORG_ID,
                person=person,
                turn=turn,
                rng=rng,
                data=data.people,
                balance=data.balance,
            )
            grown = replace(
                child,
                came_of_age_turn=turn,
                first_name=person.first_name,
                last_name=person.last_name,
                heir=person,
                reveal=reveal,
            )
            fam = fam.put(grown)
            items.append(
                log_item(turn, "family_heir_of_age", "heir", child.index, heir=person.first_name)
            )
        elif (
            child.adult
            and child.joined_turn == NEVER
            and child.own_way_turn == NEVER
            and turn - child.came_of_age_turn >= fb.heir.own_way_months
        ):
            fam = fam.put(replace(child, own_way_turn=turn, heir=None, reveal=None))
            items.append(
                log_item(turn, "family_heir_own_way", "heir", child.index, heir=child.first_name)
            )
    return fam, items


def _holders_shaken(state: CoreState, points: float) -> CoreState:
    """Each seated holder's confidence falls by `points` (the leader seen as exposed)."""
    if points <= 0:
        return state
    council = state.sub(Council)
    if not council.holders:
        return state
    holders = tuple(
        replace(h, confidence=clamp_confidence(h.confidence - points)) if h.seated else h
        for h in council.holders
    )
    return state.with_sub(replace(council, holders=holders))
