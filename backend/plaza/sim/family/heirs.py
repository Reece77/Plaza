"""Adult heirs: joining the organisation, readiness and succession (PL-M18 sub-tasks 9 and 11;
ADR PL-0021 section 7; ADR PL-0007 section 5). Ported as PATTERN from Partner Track
`backend/ptk/sim/family/succession.py` at `0bf57f6` and Tech Startup Tycoon `docs/formulas.md`
45.4-45.5, in Plaza's terms.

An adult heir is a sim-core `Person` held by the family record until the player brings them
in: they then join the members at `family.heir.rank` in `family.heir.role`, at the market rate,
like any recruit. In the council's succession they stand beside the seated holders once they
are active members at `council.holder_min_rank` or above, with a bonus of
`family.heir.bonus` x the late leader's standing. Nothing here draws.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from simcore.hiring.phases import hire
from simcore.hiring.records import with_people, with_reveals
from simcore.kernel.errors import InvalidActionError
from simcore.kernel.log import LogItem
from simcore.people.reveal import revealed_range
from simcore.state import CoreState

from plaza.sim.council import (
    LEADERSHIP,
    active_member_ids,
    log_item,
    mean_confidence,
    rank_at_least,
    revealed_mid,
)
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.family.state import NEVER, Family, Relative
from plaza.sim.members import Members
from plaza.sim.recruitment import PlazaRecruiting, commit, holder_of, market_rate_cents
from plaza.sim.state import PLAYER_ORG_ID

READINESS: Final = ("not_ready", "developing", "ready", "strong")
CONFIDENCE_MID: Final = 50.0  # tunable-exempt: the confidence scale's middle (0-100)
MONTHS_PER_YEAR: Final = 12  # tunable-exempt: the calendar


def standing(state: CoreState, data: GameData, leader_id: int) -> float:
    """The leader's standing in -1..1: (weight-averaged confidence - 50) / 50; 0 without a
    seated holder."""
    council = state.sub(Council)
    mean = mean_confidence(council, state.turn, data.balance.council, leader_id)
    if mean is None:
        return 0.0
    return max(-1.0, min(1.0, (mean - CONFIDENCE_MID) / CONFIDENCE_MID))


def heir_ids(state: CoreState) -> tuple[int, ...]:
    """The member ids of the family's heirs who joined the organisation and are still in it."""
    fam = state.sub(Family)
    if not fam.active:
        return ()
    active = active_member_ids(state)
    return tuple(r.person_id for r in fam.children() if r.person_id and r.person_id in active)


def candidates(state: CoreState, data: GameData) -> tuple[int, ...]:
    """Heirs eligible in a succession: active members at holder rank or above."""
    members = state.sub(Members)
    rank = data.balance.council.holder_min_rank
    out = []
    for pid in heir_ids(state):
        person = members.person(pid)
        if person is not None and rank_at_least(data, person.level, rank):
            out.append(pid)
    return tuple(out)


def heir_bonus(state: CoreState, data: GameData, leader_id: int) -> dict[int, float]:
    """The rating bonus each eligible heir carries into the council's choice."""
    bonus = data.balance.family.heir.bonus * standing(state, data, leader_id)
    return {pid: bonus for pid in candidates(state, data)}


def _shown_leadership(state: CoreState, relative: Relative) -> float:
    if relative.person_id:
        person = state.sub(Members).person(relative.person_id)
        if person is None:
            return 0.0
        lo, hi = revealed_mid(state, person, LEADERSHIP)
        return (lo + hi) / 2
    if relative.heir is None or relative.reveal is None:
        return 0.0
    lo, hi = revealed_range(relative.heir, relative.reveal, LEADERSHIP)
    return (lo + hi) / 2


def readiness_points(state: CoreState, data: GameData, relative: Relative, leader_id: int) -> float:
    """Shown leadership + rank above entry + years in the organisation + standing (shown terms
    only)."""
    hb = data.balance.family.heir
    points = _shown_leadership(state, relative)
    if relative.person_id:
        person = state.sub(Members).person(relative.person_id)
        if person is not None:
            keys = data.roles.rank_keys()
            above = max(0, keys.index(person.level) - keys.index(hb.rank))
            points += hb.rank_points * above
        years = (state.turn - relative.joined_turn) // MONTHS_PER_YEAR
        points += hb.year_points * min(hb.max_years, max(0, years))
    return points + hb.bonus * standing(state, data, leader_id)


def readiness(state: CoreState, data: GameData, relative: Relative, leader_id: int) -> str:
    bands = data.balance.family.heir.readiness_bands
    points = readiness_points(state, data, relative, leader_id)
    return READINESS[sum(1 for b in bands if points >= b)]


def bring_in(state: CoreState, data: GameData, index: int) -> tuple[CoreState, tuple[LogItem, ...]]:
    """An adult heir joins the organisation (`bring_in_heir`): a member id, the entry rank and
    role, the market rate, and what the organisation knew of them kept."""
    fam = state.sub(Family)
    rel = fam.relative(index)
    if (
        not fam.active
        or rel is None
        or rel.relation != "child"
        or not rel.adult
        or rel.joined_turn != NEVER
        or rel.own_way_turn != NEVER
        or rel.heir is None
        or rel.reveal is None
    ):
        raise InvalidActionError("no adult heir to bring in")
    h = holder_of(state)
    pid = h.next_id("person")
    person = replace(rel.heir, id=pid)
    reveal = replace(rel.reveal, person_id=pid)
    h = with_people(h, [person])
    h = with_reveals(h, [reveal])
    monthly = market_rate_cents(data.balance, person)
    h = hire(h, PlazaRecruiting(data), person, PLAYER_ORG_ID, monthly * MONTHS_PER_YEAR)
    state = commit(state, h)
    joined = replace(rel, person_id=pid, joined_turn=state.turn, heir=None, reveal=None)
    state = state.with_sub(fam.put(joined))
    item = log_item(state.turn, "family_heir_joined", "person", pid, heir=person.first_name)
    return state, (item,)
