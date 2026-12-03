"""Who works which site, and the sites each member can name (PL-M3b; ADR PL-0013).

Kept apart from `plaza.sim.supply` so the organisation's views can read it without a cycle.
Nothing here draws: both are deterministic functions of the state.
"""

from __future__ import annotations

from simcore.org.rules import OrgView
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.state import CellLevels
from plaza.sim.structure import known_by
from plaza.sim.supply_data import BP
from plaza.sim.supply_state import ROOT_CREW, Supply
from plaza.sim.territory_state import Territory


def site_of_members(state: CoreState, view: OrgView) -> dict[int, int]:
    """Each active member's site, for members who work one. The first unit up a member's
    chain that is assigned to a plaza decides: if it crews a site, the member works that
    site. A member whose chain has no assigned unit works the root's site, if there is one."""
    supply = state.sub(Supply)
    assigned = dict(state.sub(Territory).assignments)
    by_unit = {s.crew_unit_id: s.id for s in supply.sites if s.crew_unit_id is not None}
    root_site = by_unit.get(ROOT_CREW)
    out: dict[int, int] = {}
    for pid, unit_id in sorted(view.unit_of.items()):
        first = next((u for u in view.unit_chain(unit_id) if u in assigned), None)
        site = root_site if first is None else by_unit.get(first)
        if site is not None:
            out[pid] = site
    return out


def site_exposure_bp(state: CoreState, data: GameData, view: OrgView) -> dict[int, int]:
    """Each member's site exposure (ADR PL-0013, appended in PL-M3b without changing the
    member part): the share of the organisation's sites they can name, in basis points. A
    member can name the site they work and the sites worked by the members they can name
    (PL-M2's `known_by`, unchanged); the leader knows them all."""
    sites = {s.id for s in state.sub(Supply).sites}
    if not sites:
        return {p: 0 for p in view.unit_of}
    where = site_of_members(state, view)
    known = known_by(view, state.sub(CellLevels), data.org.default_level)
    out: dict[int, int] = {}
    for pid in sorted(view.unit_of):
        named = {where[q] for q in known.get(pid, frozenset()) | {pid} if q in where}
        if pid == view.root_leader_id:
            named = set(sites)
        out[pid] = BP * len(named & sites) // len(sites)
    return out
