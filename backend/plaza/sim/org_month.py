"""The organisation's part of the people phase (PL-M2; TST formulas.md 13, 24).

In order: members who left lose their places, seat holders with authority act
(`plaza.sim.seat_rules`, stream `seat_act`), then each member's supervisor terms and
coordination overhead are worked out and passed to PL-M1b's month (`recruitment_month`):
M_growth as sim-core's `mentoring` map and the overhead as extra hours (ADR PL-0013). After
it, the recruitment plans' delegates work their plans (`plaza.sim.delegation`; this month's
hires join their plans' units first), and the month's reorganisation nudges are added to each
member's morale (sim-core's `nudged_morale`, TST 13.7; Reece's decision 6) and cleared.
"""

from __future__ import annotations

from dataclasses import replace

from simcore.kernel.rng import RngFactory
from simcore.org.models import OrgState
from simcore.org.phase import cleared, nudged_morale
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.delegation import delegates_month
from plaza.sim.recruitment import MonthOut, Recruitment, recruitment_month
from plaza.sim.seat_rules import run_seats
from plaza.sim.structure import (
    manager_terms,
    mentoring_map,
    org_view,
    overhead_bp,
    staff,
    tidy,
)


def apply_nudges(state: CoreState) -> CoreState:
    """Add each member's recorded nudges to their morale (members whose morale is tracked
    and who are still on the books), then clear the nudges."""
    org = state.sub(OrgState)
    if not org.nudges:
        return state
    rec = state.sub(Recruitment)
    morale = {ps.person_id: ps.morale for ps in rec.person_states}
    on_books = set(staff(state))
    moved = dict(nudged_morale(org, morale.get, lambda pid: pid in on_books))
    states = tuple(
        replace(ps, morale=moved[ps.person_id]) if ps.person_id in moved else ps
        for ps in rec.person_states
    )
    return state.with_sub(replace(rec, person_states=states)).with_sub(cleared(org))


def people_and_org_month(state: CoreState, rng: RngFactory, data: GameData) -> MonthOut:
    state = tidy(state)
    state = run_seats(state, rng, data).state
    view = org_view(state)
    terms = manager_terms(state, data, view)
    overhead = overhead_bp(state, data, view, terms)
    out = recruitment_month(state, rng, data, mentoring_map(terms), overhead)
    delegated = delegates_month(out.state, rng, data)
    return MonthOut(
        apply_nudges(delegated.state),
        out.entries + delegated.entries,
        out.log + delegated.log,
    )
