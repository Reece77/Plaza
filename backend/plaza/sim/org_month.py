"""The organisation's part of the people phase (PL-M2; TST formulas.md 13, 24).

In order: members who left lose their places (from PL-M1b), seat holders with authority act
(`plaza.sim.seat_rules`, stream `seat_act`), then each member's supervisor terms and
coordination overhead are worked out for the members' month: M_growth as sim-core's
`mentoring` map and the overhead as extra hours (ADR PL-0012). After the members' month the
reorganisation nudges are cleared: morale, which applies them, arrives with PL-M1b (Reece's
decision 6).
"""

from __future__ import annotations

from simcore.kernel.rng import RngFactory
from simcore.org.models import OrgState
from simcore.org.phase import cleared
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.members import members_month
from plaza.sim.seat_rules import run_seats
from plaza.sim.structure import manager_terms, mentoring_map, org_view, overhead_bp, tidy


def people_and_org_month(state: CoreState, rng: RngFactory, data: GameData) -> CoreState:
    state = tidy(state)
    state = run_seats(state, rng, data).state
    view = org_view(state)
    terms = manager_terms(state, data, view)
    overhead = overhead_bp(state, data, view, terms)
    state = members_month(state, rng, data, mentoring_map(terms), overhead)
    return state.with_sub(cleared(state.sub(OrgState)))
