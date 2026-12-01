"""Seat holders acting under authority (PL-M2 sub-task 7; TST formulas.md 24; sim-core
`simcore.org.authority`).

Each month, in the people phase before the members' month, every seat with authority in play
whose holder sits and whose grant is enabled runs its rule, in seats.yaml's order. Each
holder draws on stream `seat_act` keyed (seat index, entity id, slot): the first uniform
decides whether the holder takes the right rule this month, with P = `right_chance(s)` from
the holder's TRUE seat score. A wrong month picks the second-best option and is recorded as
a mistake; the flag stays in the engine (views never show it).

- **Second-in-command:** puts a leader in each leaderless crew and cell, the best displayed
  fit among its members who may lead it, up to `appointments_per_month`.
- **Head of security:** tightens, by one level, each cell whose exposure is above
  `exposure_limit_bp`, most exposed first, up to `changes_per_month`. A wrong month tightens
  cells under the limit instead (a month with no cell over the limit has nothing to get
  wrong).

The chief accountant and head of logistics have no authority until PL-M4 and PL-M3c.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.org.authority import (
    ActingHolder,
    Applied,
    AuthorityKinds,
    Draws,
    HolderMonth,
    holders_acting,
    right_chance,
    run_holders,
)
from simcore.org.seat_models import LeadershipState, keep_decisions
from simcore.org.seats import seat_position, shown_midpoint, weighted_score
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.org_actions import OrgAction, SetCompartment, SetUnitLeader, apply_action
from plaza.sim.org_data import PlazaSeat
from plaza.sim.state import PLAYER_ORG_ID, CellLevels
from plaza.sim.streams import SEAT_ACT_STREAM
from plaza.sim.structure import (
    CELL,
    HEAD_OF_SECURITY,
    SECOND_IN_COMMAND,
    active_units,
    cell_exposure_bp,
    exposure_bp,
    org_view,
)

type Month = HolderMonth[CoreState, OrgAction, LedgerEntry, LogItem, PlazaSeat]
type Rule = Callable[[Month], None]
LEADS: Final = ("crew", CELL)  # unit kinds the second-in-command fills


class _NoEnergy:
    """Plaza tracks no energy yet: a holder's month is not limited by it."""

    def energy(self, state: CoreState, person_id: int) -> int | None:
        del state, person_id
        return None

    def set_energy(self, state: CoreState, person_id: int, energy: int | None) -> CoreState:
        del person_id, energy
        return state


def leader_fit(state: CoreState, data: GameData, person_id: int) -> float:
    """How well the organisation thinks a member would lead: the mean displayed midpoint of
    the manager skills (leadership, charisma, management)."""
    members = state.sub(Members)
    person = members.person(person_id)
    assert person is not None
    reveal = members.reveal(PLAYER_ORG_ID, person_id)
    keys = data.balance.org.manager_keys
    return sum(shown_midpoint(person, reveal, k) for k in keys) / len(keys)


def _second_in_command(data: GameData) -> Rule:
    def rule(m: Month) -> None:
        left = m.rail("appointments_per_month")
        roles = data.roles
        for unit in active_units(m.state):
            if left <= 0:
                break
            if unit.kind not in LEADS or unit.leader_id is not None:
                continue
            kind = data.org.kind(unit.kind)
            view = org_view(m.state)
            members = m.state.sub(Members)
            eligible = []
            for pid in view.members.get(unit.id, ()):
                person = members.person(pid)
                assert person is not None
                if roles.rank_index(person.level) >= roles.rank_index(kind.leader_min_rank):
                    eligible.append(pid)
            if not eligible:
                continue
            ranked = sorted(eligible, key=lambda p: (-leader_fit(m.state, data, p), p))
            pick = ranked[0] if m.right or len(ranked) == 1 else ranked[1]
            person = members.person(pick)
            assert person is not None
            text = f"Put {person.first_name} {person.last_name} in charge of {unit.name}."
            if m.act(SetUnitLeader(unit.id, pick), text, mistake=pick != ranked[0]):
                left -= 1

    return rule


def _head_of_security(data: GameData) -> Rule:
    levels = data.org.level_keys()

    def rule(m: Month) -> None:
        left = m.rail("changes_per_month")
        limit = m.rail("exposure_limit_bp")
        view = org_view(m.state)
        by_cell = cell_exposure_bp(view, exposure_bp(m.state, data, view))
        current = m.state.sub(CellLevels)
        loose = [c for c in sorted(by_cell) if current.of(c, data.org.default_level) != levels[-1]]
        over = sorted((c for c in loose if by_cell[c] > limit), key=lambda c: (-by_cell[c], c))
        if m.right or not over:
            targets, mistake = over, False
        else:  # a wrong month with work to do: the cells that needed it least
            under = sorted((c for c in loose if by_cell[c] <= limit), key=lambda c: (by_cell[c], c))
            targets, mistake = under, True
        for c in targets:
            if left <= 0:
                break
            level = current.of(c, data.org.default_level)
            tighter = levels[levels.index(level) + 1]
            name = view.units[c].name
            if m.act(SetCompartment(c, tighter), f"Tightened {name} to {tighter}.", mistake):
                left -= 1

    return rule


def _kinds(data: GameData) -> AuthorityKinds[CoreState, OrgAction, LedgerEntry, LogItem]:
    kinds: AuthorityKinds[CoreState, OrgAction, LedgerEntry, LogItem] = AuthorityKinds()

    def handle(
        state: CoreState, action: OrgAction, draws: Draws
    ) -> Applied[CoreState, LedgerEntry, LogItem]:
        del draws
        return Applied(apply_action(state, action, data))

    kinds.register("set_unit_leader", handle)
    kinds.register("set_compartment", handle)
    return kinds


@dataclass(frozen=True, slots=True)
class SeatMonth:
    state: CoreState
    acted: int  # decisions taken this month


def run_seats(state: CoreState, rng: RngFactory, data: GameData) -> SeatMonth:
    """Every holder with an enabled grant acts (TST 24.1-24.2), then the decisions kept for
    `authority.keep_decision_turns` months."""
    seats = data.seats.seats
    ls = state.sub(LeadershipState)
    terms = data.balance.authority
    acting = holders_acting(
        seats,
        in_play=lambda _s: True,
        slots=lambda _s: (0,),
        authority=lambda s, slot: ls.authority(PLAYER_ORG_ID, s.key, slot),
        seated=lambda s, slot: (
            None if (h := ls.holder(PLAYER_ORG_ID, s.key, slot)) is None else h.person_id
        ),
    )

    def chance(st: CoreState, h: ActingHolder[PlazaSeat]) -> float:
        person = st.sub(Members).person(h.person_id)
        assert person is not None
        return right_chance(weighted_score(person, h.seat.weights), terms.quality)

    rules: dict[str, Rule] = {
        SECOND_IN_COMMAND: _second_in_command(data),
        HEAD_OF_SECURITY: _head_of_security(data),
    }
    run = run_holders(
        state,
        turn=state.turn,
        entity_id=PLAYER_ORG_ID,
        holders=acting,
        rules=rules,
        kinds=_kinds(data),
        rng=rng,
        stream=SEAT_ACT_STREAM,
        seat_position=lambda key: seat_position(seats, key),
        chance=chance,
        energy=_NoEnergy(),
        energy_per_month=terms.energy_per_month,
    )
    out = run.state
    kept = keep_decisions(
        out.sub(LeadershipState), state.turn, run.decisions, terms.keep_decision_turns
    )
    return SeatMonth(out.with_sub(kept), len(run.decisions))
