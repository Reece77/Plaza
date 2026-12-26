"""Who the leader can sit down with, and what each counterpart starts from (PL-M15; ADR PL-0023
sections 1 and 2). Nothing here draws.

`refusal` is the one rule for opening a sit-down: the screens list what it allows and the
action raises what it says. It names only what the player sees. `chances` are hidden.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from simcore.governance import CONFIDENCE_NEUTRAL
from simcore.state import CoreState

from plaza.sim.agency_state import Enforcement
from plaza.sim.conflict import shared_enemies, truce_chance_bp
from plaza.sim.conflict_state import Conflict, War
from plaza.sim.corridors import region_of
from plaza.sim.council import name_of
from plaza.sim.council_state import NO_VOTE, Council, MotionSeat
from plaza.sim.data_models import GameData
from plaza.sim.imports import lane_terms, refuses
from plaza.sim.imports_state import Imports
from plaza.sim.logistics import RIVAL, plaza_status, route_terms
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.rivals_state import Rival, Rivals
from plaza.sim.sitdowns.config import BP
from plaza.sim.sitdowns.state import (
    ABOUT,
    COUNCIL,
    PRODUCER,
    SUPPLIER,
    TOLL,
    TRUCE,
    Sitdowns,
)
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply import available
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory

RELATION_SCALE: Final = 100  # tunable-exempt: relations run from -100 to 100
MIDDLE_BP: Final = BP // 2  # tunable-exempt: the middle of a personality's truce_bp


@dataclass(frozen=True, slots=True)
class Counterpart:
    """One the leader could sit down with: `who` and `target_id` are what a wait is kept on."""

    about: str
    subject_id: int
    member_id: int
    name: str
    who: str
    target_id: int


def code(about: str) -> int:
    """The first part of row 61's key."""
    return ABOUT.index(about) + 1


def war_with(state: CoreState, rival_id: int) -> War | None:
    return state.sub(Conflict).at_war(PLAYER_ORG_ID, rival_id)


def tolling_rivals(state: CoreState, data: GameData) -> tuple[int, ...]:
    """The rivals whose toll the player's cargo meets: on an open route, or on an import lane
    once the player has bought an import."""
    found: set[int] = set()
    for r in state.sub(Logistics).routes:
        found |= {rid for _k, rid, _f in route_terms(state, data, r.route_id).rival_tolls if rid}
    if any(p.lots_bought for p in state.sub(Imports).producers):
        for lane in data.catalogue.import_lanes:
            for key in lane.plazas:
                if plaza_status(state, data, key) == RIVAL:
                    found.add(lane_terms(state, data, lane, key).toll_rival_id)
    return tuple(sorted(found - {0}))


def _seat(state: CoreState, motion_id: int, person_id: int) -> MotionSeat | None:
    council = state.sub(Council)
    motion = council.motion(motion_id)
    if motion is None or motion.status != "open":
        return None
    return next((s for s in council.seats_of(motion_id) if s.person_id == person_id), None)


def counterpart(
    state: CoreState, data: GameData, about: str, subject_id: int, member_id: int = 0
) -> Counterpart | None:
    """The counterpart named, or None if there is none such to sit down with now."""
    if about in (TRUCE, TOLL):
        rival = state.sub(Rivals).rival(subject_id)
        if rival is None or not rival.active:
            return None
        at_war = war_with(state, rival.id) is not None
        if about == TRUCE and not (at_war and data.balance.conflict.enabled):
            return None
        if about == TOLL and (at_war or rival.id not in tolling_rivals(state, data)):
            return None
        return Counterpart(about, rival.id, 0, rival.name, "rival", rival.id)
    if about == SUPPLIER:
        supplier = state.sub(Supply).supplier(subject_id)
        if supplier is None or not available(supplier, state.turn):
            return None
        return Counterpart(about, supplier.id, 0, supplier.name, "supplier", supplier.id)
    if about == PRODUCER:
        producer = state.sub(Imports).producer(subject_id)
        if producer is None or not data.balance.imports.enabled:
            return None
        return Counterpart(about, producer.id, 0, producer.name, "producer", producer.id)
    if about == COUNCIL:
        seat = _seat(state, subject_id, member_id)
        if seat is None:
            return None
        name = name_of(state, member_id)
        return Counterpart(about, subject_id, member_id, name, "member", member_id)
    return None


def counterparts(state: CoreState, data: GameData) -> tuple[Counterpart, ...]:
    """Everyone the leader has something to bargain over with, in the order of `ABOUT`."""
    tolling = set(tolling_rivals(state, data))
    keys: list[tuple[str, int, int]] = []
    keys += [(TRUCE, r.id, 0) for r in state.sub(Rivals).active() if war_with(state, r.id)]
    known = sorted(state.sub(Supply).suppliers, key=lambda s: (-s.months_ordered, s.id))
    keys += [(SUPPLIER, s.id, 0) for s in known]  # those the player orders from first
    keys += [(PRODUCER, p.id, 0) for p in state.sub(Imports).producers]
    keys += [(TOLL, rid, 0) for rid in sorted(tolling)]
    council = state.sub(Council)
    for m in council.open_motions():
        keys += [(COUNCIL, m.id, s.person_id) for s in council.seats_of(m.id)]
    found = (counterpart(state, data, *key) for key in keys)
    return tuple(c for c in found if c is not None)


def not_yet(c: Counterpart) -> str:
    """The refusal of a counterpart whose wait runs."""
    return f"{c.name} will not sit down again yet"


def refusal(state: CoreState, data: GameData, c: Counterpart) -> str | None:
    """Why the leader cannot sit down with `c` now, or None. Energy is checked as it is spent."""
    sitdowns = state.sub(Sitdowns)
    if sitdowns.current is not None:
        return "finish the sit-down you are in first"
    if state.sub(Enforcement).in_custody and c.about != COUNCIL:
        return "in custody the leader can sit down with the council only"
    if c.about == COUNCIL:
        council, lobby = state.sub(Council), data.balance.council.lobby
        seat = _seat(state, c.subject_id, c.member_id)
        if seat is None:
            return "that member has no seat on this motion"
        if seat.fixed != NO_VOTE:
            return "that member's vote is already decided"
        if seat.sitdown or sitdowns.held_on(c.subject_id, c.member_id):
            return "you have already sat down with that member on this motion"
        if council.sitdowns_used >= lobby.sitdowns_per_meeting:
            return "no sit-downs left for this meeting"
    if c.about == PRODUCER:
        producer = state.sub(Imports).producer(c.subject_id)
        if producer is not None and refuses(data, producer):
            return f"{c.name} refuses to deal until it is paid"
    if state.turn < sitdowns.wait(c.who, c.target_id):
        return not_yet(c)
    return None


# --- what the counterpart starts from (hidden) ----------------------------------------------------


def _clamp(bp: int) -> int:
    return max(0, min(BP, bp))


def _truce(state: CoreState, data: GameData, rival_id: int) -> tuple[int, ...]:
    war = war_with(state, rival_id)
    assert war is not None
    table = data.balance.sitdowns.truce
    base = truce_chance_bp(state, data, war, rival_id)
    offered = any(o.war_id == war.id for o in state.sub(Conflict).offers)
    usual = data.balance.conflict.truce.months
    return tuple(
        # a rival that has itself offered a truce accepts the usual one, or a shorter
        BP if offered and months <= usual else _clamp(base * factor // BP)
        for months, factor in zip(table.values, table.chance_bp, strict=True)
    )


def _moved(chances: tuple[int, ...], by: int) -> tuple[int, ...]:
    return tuple(_clamp(c + by) for c in chances)


def _supplier(state: CoreState, data: GameData, supplier_id: int) -> tuple[int, ...]:
    t = data.balance.sitdowns.supplier
    supplier = state.sub(Supply).supplier(supplier_id)
    assert supplier is not None
    return _moved(t.chance_bp, min(t.record_cap_bp, t.per_month_bp * supplier.months_ordered))


def present_in(state: CoreState, data: GameData, region_key: str) -> bool:
    """Whether the player holds a plaza in the region."""
    held = {region_of(data, p) for p in state.sub(Territory).held_ids()}
    regions = (data.corridors.region(r) for r in held)
    return any(r is not None and r.key == region_key for r in regions)


def _producer(state: CoreState, data: GameData, producer_id: int) -> tuple[int, ...]:
    t = data.balance.sitdowns.producer
    p = state.sub(Imports).producer(producer_id)
    assert p is not None
    record = t.on_time_bp * p.months_on_time - t.late_bp * p.months_late
    record = max(-t.record_cap_bp, min(t.record_cap_bp, record))
    near = t.present_bp if present_in(state, data, t.home_region) else 0
    return _moved(t.chance_bp, record + near)


def _toll(state: CoreState, data: GameData, rival: Rival) -> tuple[int, ...]:
    t = data.balance.sitdowns.toll
    temper = data.rivals.personality(rival.personality).truce_bp - MIDDLE_BP
    by = t.temper_weight_bp * temper // MIDDLE_BP
    by += t.relation_weight_bp * rival.relation(PLAYER_ORG_ID) // RELATION_SCALE
    return _moved(t.chance_bp, by)


def _council(state: CoreState, data: GameData, person_id: int) -> tuple[int, ...]:
    t = data.balance.sitdowns.council
    holder = state.sub(Council).holder(person_id)
    confidence = CONFIDENCE_NEUTRAL if holder is None else holder.confidence
    share = (confidence - CONFIDENCE_NEUTRAL) / CONFIDENCE_NEUTRAL
    return _moved(t.chance_bp, round(t.confidence_weight_bp * share))


def chances(state: CoreState, data: GameData, c: Counterpart) -> tuple[int, ...]:
    """HIDDEN: the chance of each step before anything is said."""
    if c.about == TRUCE:
        return _truce(state, data, c.subject_id)
    if c.about == SUPPLIER:
        return _supplier(state, data, c.subject_id)
    if c.about == PRODUCER:
        return _producer(state, data, c.subject_id)
    if c.about == TOLL:
        rival = state.sub(Rivals).rival(c.subject_id)
        assert rival is not None
        return _toll(state, data, rival)
    return _council(state, data, c.member_id)


def traits(state: CoreState, data: GameData, c: Counterpart) -> dict[str, float]:
    """HIDDEN: the counterpart's traits that weigh a move: a member's own, a rival's from its
    personality; a supplier or producer has none (every factor is 1)."""
    if c.about == COUNCIL:
        person = state.sub(Members).person(c.member_id)
        return {} if person is None else dict(person.personality.items)
    if c.about in (TRUCE, TOLL):
        rival = state.sub(Rivals).rival(c.subject_id)
        table = data.balance.sitdowns.rival_traits
        return {} if rival is None else table.get(rival.personality, {})
    return {}


# --- what the player can point to (shown) ---------------------------------------------------------


def common_ground(state: CoreState, data: GameData, c: Counterpart) -> bool:
    """A shared enemy, an alliance or a clean payment record with the counterpart."""
    if c.about in (TRUCE, TOLL):
        allied = state.sub(Conflict).allied(PLAYER_ORG_ID, c.subject_id) is not None
        return allied or shared_enemies(state, PLAYER_ORG_ID, c.subject_id) > 0
    if c.about == SUPPLIER:
        supplier = state.sub(Supply).supplier(c.subject_id)
        needed = data.balance.sitdowns.supplier.clean_months
        return supplier is not None and supplier.months_ordered >= needed
    if c.about == PRODUCER:
        p = state.sub(Imports).producer(c.subject_id)
        return p is not None and p.months_on_time > 0 and p.months_late == 0
    holder = state.sub(Council).holder(c.member_id)
    return holder is not None and holder.months_counted > 0 and holder.owed == 0


def months_text(n: int) -> str:
    return "1 month" if n == 1 else f"{n} months"


def facts(state: CoreState, data: GameData, c: Counterpart) -> tuple[str, ...]:
    """The shown facts a `reason` may name: each one the player can read on another screen."""
    turn = state.turn
    if c.about == TRUCE:
        war = war_with(state, c.subject_id)
        assert war is not None
        side = war.side_of(PLAYER_ORG_ID)
        assert side is not None
        out = [f"The war has run for {months_text(max(1, turn - war.opened_turn + 1))}."]
        lost = war.totals(side).members_lost
        if lost:
            out.append(f"It has cost us {lost} member{'' if lost == 1 else 's'}.")
        if any(o.war_id == war.id for o in state.sub(Conflict).offers):
            out.append(f"{c.name} has itself offered a truce.")
        return tuple(out)
    if c.about == SUPPLIER:
        supplier = state.sub(Supply).supplier(c.subject_id)
        assert supplier is not None
        out = []
        if supplier.months_ordered:
            out.append(f"We have ordered in {months_text(supplier.months_ordered)}.")
        out.append(f"We run {len(state.sub(Supply).sites)} production site(s).")
        return tuple(out)
    if c.about == PRODUCER:
        p = state.sub(Imports).producer(c.subject_id)
        assert p is not None
        out = [f"We have bought {p.lots_bought} lots."]
        if p.months_on_time:
            out.append(f"We have paid on time in {months_text(p.months_on_time)}.")
        if present_in(state, data, data.balance.sitdowns.producer.home_region):
            out.append("We hold a plaza in the region.")
        return tuple(out)
    if c.about == TOLL:
        opened = state.sub(Logistics).routes
        tolls = (route_terms(state, data, r.route_id).rival_tolls for r in opened)
        routes = sum(any(rid == c.subject_id for _k, rid, _f in found) for found in tolls)
        out = [
            f"{routes} of our open routes cross your plazas."
            if routes
            else "Our imports land at your plaza."
        ]
        if state.sub(Conflict).allied(PLAYER_ORG_ID, c.subject_id) is not None:
            out.append("The two of us are allied.")
        return tuple(out)
    council = state.sub(Council)
    holder = council.holder(c.member_id)
    out = [f"The tribute rule is {council.rate_bp / 100:g}%."]
    if holder is not None:
        out.append(f"You have held your plaza for {months_text(max(1, turn - holder.since_turn))}.")
        if holder.months_counted and holder.share_12_cents >= holder.expected_12_cents:
            out.append("Your share has met what was expected.")
    return tuple(out)
