"""PL-M10c sub-task 7 (PL-M5b question 8, follow-up b; ADR PL-0020 section 5): in custody,
the leader's own work counts at custody's share wherever they are counted as a worker or a
leader: a site's crew, a route's crew, a plaza's presence and the leadership term of morale.
Before the extradition era the share is `custody.influence_bp`, from it
`custody.extradition_influence_bp`."""

from __future__ import annotations

from dataclasses import replace

import pytest
from simcore.state import CoreState

from plaza.sim.agency_state import AgencyState, Enforcement
from plaza.sim.council import custody_influence
from plaza.sim.custody import AT_LIBERTY, LEADER_IN_CUSTODY, custody_share
from plaza.sim.data_models import GameData
from plaza.sim.logistics import crew_by_route, route_of_members
from plaza.sim.logistics_state import Logistics
from plaza.sim.logistics_views import explain_capacity
from plaza.sim.members import Members
from plaza.sim.recruitment import PlazaRecruiting, holder_of, leadership_term
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import org_view, player_person
from plaza.sim.supply import crew_by_site
from plaza.sim.supply_crews import site_of_members
from plaza.sim.supply_state import ROOT_CREW
from plaza.sim.territory import plaza_of_members, weights_by_plaza
from plaza.sim.territory_state import Territory
from plaza.sim.territory_views import explain_control
from tests.support import started

BP = 10_000


def _held(state: CoreState, era: str | None = None) -> CoreState:
    state = state.with_sub(replace(state.sub(Enforcement), custody_case=1))
    if era is not None:
        state = state.with_sub(replace(state.sub(AgencyState), era=era))
    return state


def _root_crews_route(state: CoreState) -> CoreState:
    """The root crews the start route, so the leader works it."""
    lg = state.sub(Logistics)
    route = lg.routes[0]
    return state.with_sub(lg.put_route(replace(route, crew_unit_id=ROOT_CREW)))


@pytest.fixture
def fresh(data: GameData) -> CoreState:
    return _root_crews_route(started(data))


def _role_weight(state: CoreState, rw: object) -> float:
    leader = state.sub(Members).person(player_person(state))
    assert leader is not None
    return rw.of(leader.role)  # type: ignore[attr-defined, no-any-return]


@pytest.mark.parametrize(("era", "key"), [(None, "influence_bp"), ("extradition", "x")])
def test_the_share_before_and_after_the_extradition_shock(
    fresh: CoreState, data: GameData, era: str | None, key: str
) -> None:
    t = data.balance.agency.custody
    bp = t.influence_bp if key == "influence_bp" else t.extradition_influence_bp
    assert custody_share(fresh, data) == AT_LIBERTY
    held = _held(fresh, era)
    assert custody_share(held, data) == bp / BP
    assert custody_influence(held, data) == custody_share(held, data)  # one rule for both


@pytest.mark.parametrize("era", [None, "extradition"])
def test_each_term_counts_the_leader_at_custodys_share(
    fresh: CoreState, data: GameData, era: str | None
) -> None:
    held = _held(fresh, era)
    share = custody_share(held, data)
    assert share < 1.0
    view = org_view(fresh)
    leader = player_person(fresh)
    site = site_of_members(fresh, view)[leader]
    route = route_of_members(fresh, view)[leader]
    plaza = plaza_of_members(fresh.sub(Territory), view)[leader]
    cases = (
        (crew_by_site, data.balance.supply.role_weight, site),
        (crew_by_route, data.balance.logistics.role_weight, route),
    )
    for fn, rw, place in cases:
        free = fn(fresh, data, view)[place]
        jail = fn(held, data, view)[place]
        own = _role_weight(fresh, rw)
        assert jail[1] == free[1]  # the headcount is unchanged
        assert jail[0] == pytest.approx(free[0] - own * (1 - share))
    free_w, free_n = weights_by_plaza(fresh, data, view)
    jail_w, jail_n = weights_by_plaza(held, data, view)
    own = _role_weight(fresh, data.balance.territory.role_weight)
    assert jail_n == free_n
    assert jail_w[plaza] == pytest.approx(free_w[plaza] - own * (1 - share))
    # The leadership term of every member's morale is scaled by the same share.
    h = holder_of(fresh)
    term = leadership_term(h, PLAYER_ORG_ID, data.balance)
    member = next(e for e in h.staff(PLAYER_ORG_ID) if e.person_id != leader)
    person = h.person(member.person_id)
    at_liberty = PlazaRecruiting(data).extra_morale_terms(h, member, person, None)
    in_custody = PlazaRecruiting(data, leader_share=share).extra_morale_terms(
        h, member, person, None
    )
    assert at_liberty[1] == term
    assert in_custody[1] == pytest.approx(term * share)
    assert in_custody[0] == at_liberty[0]


def test_other_members_are_not_scaled(fresh: CoreState, data: GameData) -> None:
    held = _held(fresh)
    view = org_view(fresh)
    leader = player_person(fresh)
    sites = site_of_members(fresh, view)
    others = {s for p, s in sites.items() if p != leader} - {sites[leader]}
    for site in others:
        assert crew_by_site(held, data, view)[site] == crew_by_site(fresh, data, view)[site]


def test_explain_names_the_leader_in_custody(fresh: CoreState, data: GameData) -> None:
    held = _held(fresh)
    view = org_view(fresh)
    leader = player_person(fresh)
    plaza = plaza_of_members(fresh.sub(Territory), view)[leader]
    route = route_of_members(fresh, view)[leader]
    share_bp = round(custody_share(held, data) * BP)
    for state, expect in ((fresh, False), (held, True)):
        notes = [
            n for n in explain_control(state, data, plaza).notes if LEADER_IN_CUSTODY in n.label
        ]
        assert bool(notes) is expect and all(n.value == share_bp for n in notes)
        route_notes = [
            n for n in explain_capacity(state, data, route).notes if LEADER_IN_CUSTODY in n.label
        ]
        assert bool(route_notes) is expect
