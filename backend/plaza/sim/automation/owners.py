"""Who may own an area, how well, and the shown fit (PL-M17; ADR PL-0017 sections 2 and 4;
TST formulas.md 40.1 and 40.3, PATTERN from TST `backend/tst/sim/automation/owners.py` at
`47e366d9`).

- A seat holder may own its seat's area; the second-in-command may own any area; an **area
  lead** (an active member at `automation.lead_min_rank` or above whose role is one of the
  area's `lead_roles`) may own it; the leader never owns one.
- The owner's **true** area score (engine only) sets their month's quality through sim-core's
  `run_areas`: a seat holder in its own seat's area uses the seat's weights, anyone else the
  area's.
- The screen shows a **fit band** from the displayed ranges only (sim-core's `shown_score`),
  never the score.
"""

from __future__ import annotations

from typing import Final, Literal

from simcore.kernel.scale import ATTR_NEUTRAL
from simcore.org.seat_models import LeadershipState
from simcore.org.seats import FitBand, fit_band_of, shown_score, weighted_score
from simcore.state import CoreState

from plaza.sim.automation.config import AreaDef
from plaza.sim.automation.state import Automation
from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import SECOND_IN_COMMAND, root_leader, staff

BP: Final = 10_000  # tunable-exempt: basis points in one
type OwnerKind = Literal["seat", "second_in_command", "lead"]
SCORE_SCALE: Final = 20.0  # tunable-exempt: attributes run 1-20; skill share = score / 20


def seat_of(state: CoreState, person_id: int) -> str | None:
    """The seat the member holds in the player's organisation, if any."""
    held = state.sub(LeadershipState).seats_of(person_id)
    return next((h.seat for h in held if h.entity_id == PLAYER_ORG_ID), None)


def owner_kind(state: CoreState, data: GameData, area: AreaDef, person_id: int) -> OwnerKind | None:
    """How the member may own the area, or None if they may not (TST 40.1)."""
    if person_id == root_leader(state) or person_id not in staff(state):
        return None
    person = state.sub(Members).person(person_id)
    if person is None:
        return None
    seat = seat_of(state, person_id)
    if area.seat is not None and seat == area.seat:
        return "seat"
    if seat == SECOND_IN_COMMAND:
        return "second_in_command"
    roles = data.roles
    floor = roles.rank_index(data.balance.automation.lead_min_rank)
    if person.role in area.lead_roles and roles.rank_index(person.level) >= floor:
        return "lead"
    return None


def eligible(state: CoreState, data: GameData, area: AreaDef) -> tuple[int, ...]:
    return tuple(pid for pid in staff(state) if owner_kind(state, data, area, pid) is not None)


def _weights(state: CoreState, data: GameData, area: AreaDef, person_id: int) -> dict[str, float]:
    if area.seat is not None and seat_of(state, person_id) == area.seat:
        return dict(data.seats.seat(area.seat).weights)
    return dict(area.weights)


def true_score(state: CoreState, data: GameData, area: AreaDef, person_id: int) -> float:
    """The owner's TRUE area score, 1-20: engine only, never shown (TST 18.8)."""
    person = state.sub(Members).person(person_id)
    assert person is not None
    return weighted_score(person, _weights(state, data, area, person_id))


def skill_share(state: CoreState, data: GameData, area: AreaDef, person_id: int) -> float:
    """`run_areas`' skill share, 0..1, less the owner's overload (PL-M20b)."""
    share = true_score(state, data, area, person_id) / SCORE_SCALE
    return max(0.0, share - overload(data, state.sub(Automation), person_id))


def areas_past(data: GameData, automation: Automation, person_id: int) -> int:
    """The areas a member runs past the ones they can run without loss (PL-M20b)."""
    return max(0, len(automation.areas_of(person_id)) - data.balance.automation.free_areas)


def overload(data: GameData, automation: Automation, person_id: int) -> float:
    """The skill share an owner loses on every area they run, for the areas past
    `automation.free_areas` (PL-M20b, question 9)."""
    return areas_past(data, automation, person_id) * data.balance.automation.overload_bp / BP


def shown_fit(state: CoreState, data: GameData, area: AreaDef, person_id: int) -> FitBand:
    """The fit band the Automation screen shows, from displayed ranges only."""
    members = state.sub(Members)
    person = members.person(person_id)
    assert person is not None
    reveal = members.reveal(PLAYER_ORG_ID, person_id)
    score = shown_score(person, reveal, _weights(state, data, area, person_id), float(ATTR_NEUTRAL))
    return fit_band_of(score, data.balance.seats.fit_bands)


def shown_rank(state: CoreState, data: GameData, area: AreaDef, person_id: int) -> float:
    """The displayed score, for ordering candidates and "Automate everything" (never shown)."""
    members = state.sub(Members)
    person = members.person(person_id)
    assert person is not None
    reveal = members.reveal(PLAYER_ORG_ID, person_id)
    weights = _weights(state, data, area, person_id)
    return shown_score(person, reveal, weights, float(ATTR_NEUTRAL))


def default_limit(data: GameData, dirty_cash: int) -> int:
    """2% of dirty cash at home, rounded down to $1,000, at least $5,000 (TST 40.2)."""
    bal = data.balance.automation
    raw = max(0, dirty_cash) * bal.default_limit_bp // 10_000
    rounded = raw // bal.limit_round_cents * bal.limit_round_cents
    return max(bal.min_limit_cents, rounded)


def energy_used(data: GameData, automation: Automation, person_id: int) -> int:
    """The energy a member's areas take a month."""
    return sum(data.automation.area(k).energy for k in automation.areas_of(person_id))


def cannot_automate(state: CoreState, data: GameData, area: AreaDef) -> str | None:
    """Why nobody can own the area yet, and how to fix it; None when someone can."""
    if eligible(state, data, area):
        return None
    roles = " or ".join(_a(data.roles.role(r).label.lower()) for r in area.lead_roles)
    rank = next(r.label for r in data.roles.ranks if r.key == data.balance.automation.lead_min_rank)
    if area.seat is not None:
        seat = data.seats.seat(area.seat).label.lower()
        return (
            f"Fill the {seat} or second-in-command seat, or have {roles} "
            f"at {rank.lower()} rank or above."
        )
    return f"Fill the second-in-command seat, or have {roles} at {rank.lower()} rank or above."


def _a(noun: str) -> str:
    return f"an {noun}" if noun[:1] in "aeiou" else f"a {noun}"


def seat_acts(state: CoreState, data: GameData, area: AreaDef, person_id: int) -> bool:
    """The member holds the area's seat and that seat acts under its authority (the seat rule
    does the seat's part of the area, in the people phase, on stream `seat_act`)."""
    if area.seat is None or seat_of(state, person_id) != area.seat:
        return False
    grant = state.sub(LeadershipState).authority(PLAYER_ORG_ID, area.seat)
    return grant is not None and grant.enabled
