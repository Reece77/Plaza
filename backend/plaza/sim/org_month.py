"""The organisation's part of the people phase (PL-M2; TST formulas.md 13, 24).

In order: members who left lose their places, seat holders with authority act
(`plaza.sim.seat_rules`, stream `seat_act`), then each member's supervisor terms and
coordination overhead are worked out and passed to PL-M1b's month (`recruitment_month`):
M_growth as sim-core's `mentoring` map and the overhead as extra hours (ADR PL-0013). After
it, the recruitment plans' delegates work their plans (`plaza.sim.delegation`; this month's
hires join their plans' units first), and the month's reorganisation nudges are added to each
member's morale (sim-core's `nudged_morale`, TST 13.7; Reece's decision 6) and cleared.

From PL-M3a each member's hours fall in the plaza they work (`plaza.sim.territory`), so their
familiarity grows there, and a recruit's home plaza is the organisation's in their region.
"""

from __future__ import annotations

from dataclasses import replace

from simcore.kernel.rng import RngFactory
from simcore.org.models import OrgState
from simcore.org.phase import cleared, nudged_morale
from simcore.state import CoreState

from plaza.sim.colleagues import colleagues_step
from plaza.sim.data_models import GameData
from plaza.sim.delegation import delegates_month
from plaza.sim.informants import cut_out_overhead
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
from plaza.sim.territory import home_areas_by_zone, plaza_key_of_members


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


def people_and_org_month(
    state: CoreState, rng: RngFactory, data: GameData, dirty_cash: int | None = None
) -> MonthOut:
    """`dirty_cash` (PL-M4): the balance as the phase starts, which payroll is limited by."""
    state = tidy(state)
    state = run_seats(state, rng, data).state
    view = org_view(state)
    terms = manager_terms(state, data, view)
    overhead = overhead_bp(state, data, view, terms)
    extra = cut_out_overhead(state, data)  # PL-M5b: cut-out members lose part of their month
    if extra:
        overhead = {p: overhead.get(p, 0) + extra.get(p, 0) for p in set(overhead) | set(extra)}
    areas, home = plaza_key_of_members(state, data, view)
    out = recruitment_month(
        state,
        rng,
        data,
        mentoring_map(terms),
        overhead,
        areas=areas,
        default_area=home,
        home_areas=home_areas_by_zone(state, data),
        dirty_cash=dirty_cash,
    )
    delegated = delegates_month(out.state, rng, data)
    state = colleagues_step(delegated.state, data)  # PL-M10c: after the month's departures
    return MonthOut(
        apply_nudges(state),
        out.entries + delegated.entries,
        out.log + delegated.log,
    )
