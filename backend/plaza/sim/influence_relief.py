"""What reach lowers, read from the month's relief table (PL-M16 sub-task 4; ADR PL-0016
section 2).

The `influence` phase sets `Influence.relief` through `INFLUENCE_EFFECTS`; the odds it lowers
read it here and nowhere else. Every function returns exactly "no relief" (0 points, a factor
of 10,000, no arrest spared) when the table is empty, so a game without reach is unchanged.

A case's **venue** is the plaza of its target: a site's or a front's plaza; the plaza a member
works (the leader works the home plaza); the organisation's home plaza; and for a route, the
plaza on its path with the most relief of the key in question. Rival cases have no venue.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from simcore.state import CoreState

from plaza.sim.agency_state import EXTRADITION_ERAS
from plaza.sim.data_models import GameData
from plaza.sim.heat_state import HeatRecord
from plaza.sim.influence_data import BP
from plaza.sim.influence_state import Influence

EARLY_STAGES: Final = ("surveillance", "investigation")  # politics reach (case_early)
LATE_STAGES: Final = ("indictment", "trial")  # courts reach (case_late)
CORRUPTION: Final = "corruption"  # the heat relief source (ADR PL-0005 section 2)


def any_relief(state: CoreState, key: str) -> bool:
    return any(r.key == key for r in state.sub(Influence).relief)


def relief_at(state: CoreState, plaza_id: int | None, key: str) -> int:
    if plaza_id is None:
        return 0
    return state.sub(Influence).relief_on(plaza_id, key)


def route_plaza_ids(data: GameData, route_id: int) -> tuple[int, ...]:
    """The plaza ids on a route's path (a route of `routes.yaml`, not an import lane)."""
    route = data.catalogue.route(route_id)
    if route is None:
        return ()
    out = []
    for key in route.path:
        plaza = data.world.plaza(key)
        if plaza is not None:
            out.append(plaza.id)
    return tuple(out)


def member_plazas(state: CoreState) -> dict[int, int]:
    """Each active member's plaza (`territory.plaza_of_members`)."""
    from plaza.sim.structure import org_view
    from plaza.sim.territory import plaza_of_members
    from plaza.sim.territory_state import Territory

    return plaza_of_members(state.sub(Territory), org_view(state))


def home_plaza(state: CoreState) -> int | None:
    from plaza.sim.territory_state import Territory

    home = state.sub(Territory).home_plaza_id
    return home if home else None


def venue(state: CoreState, kind: str, target_id: int) -> int | None:
    """A non-route case's venue plaza (the module docstring), or None."""
    from plaza.sim.books_state import Books
    from plaza.sim.supply_state import Supply

    if kind == "site":
        site = state.sub(Supply).site(target_id)
        return None if site is None else site.plaza_id
    if kind == "front":
        front = state.sub(Books).front(target_id)
        return None if front is None else front.plaza_id
    if kind == "person":
        return member_plazas(state).get(target_id, home_plaza(state))
    if kind == "organisation":
        return home_plaza(state)
    return None  # a rival, or a route (read by path)


def case_relief(state: CoreState, data: GameData, kind: str, target_id: int, key: str) -> int:
    """`key`'s relief at a case's venue: for a route, the most on its path."""
    if not any_relief(state, key):
        return 0
    if kind == "route":
        return max((relief_at(state, p, key) for p in route_plaza_ids(data, target_id)), default=0)
    return relief_at(state, venue(state, kind, target_id), key)


def case_reach_bp(
    state: CoreState, data: GameData, kind: str, target_id: int, stage_index: int
) -> int:
    """The `reach` term of a case's odds at a stage: politics reach at surveillance and
    investigation, courts reach at indictment and trial (scaled in the extradition eras of the
    agency whose target it is: PL-M20)."""
    from plaza.sim.abroad import agency_for
    from plaza.sim.agency_data import STAGES

    if kind == "rival" or not state.sub(Influence).relief:
        return 0
    stage = STAGES[stage_index]
    if stage in EARLY_STAGES:
        return case_relief(state, data, kind, target_id, "case_early")
    if stage in LATE_STAGES:
        bp = case_relief(state, data, kind, target_id, "case_late")
        if agency_for(state, data, kind, target_id).era in EXTRADITION_ERAS:
            bp = bp * data.balance.influence.extradition_courts_bp // BP
        return bp
    return 0


def discovery_bp(state: CoreState, data: GameData, kind: str, target_id: int) -> int:
    """Police reach's raid warning: extra discovery points a month on a hidden case."""
    if kind == "rival":
        return 0
    return case_relief(state, data, kind, target_id, "case_discovery")


def raid_cuts(state: CoreState, site_plaza_id: int | None) -> tuple[int, int]:
    """(equipment chance cut in bp, arrests spared) for a raid on a site in the plaza."""
    return (
        relief_at(state, site_plaza_id, "raid_equipment"),
        relief_at(state, site_plaza_id, "raid_arrests"),
    )


def customs_factor_bp(state: CoreState, plaza_ids: tuple[int, ...]) -> int:
    """The seizure factor from customs reach: 10,000 less the most relief on the plazas."""
    if not plaza_ids or not any_relief(state, "seizure"):
        return BP
    return BP - max(relief_at(state, p, "seizure") for p in plaza_ids)


# --- the heat relief provider (ADR PL-0005 section 2; PL-M5a question 13) ----------------------


_MEMO: list[tuple[object, object, dict[int, int]]] = []


def _member_plazas_memo(state: CoreState) -> dict[int, int]:
    """`member_plazas` kept for the sub-states it was read from (the heat phase asks once a
    record; the answer depends only on the structure and the territory, which the phase does
    not change). A pure cache: the same inputs give the same map."""
    from simcore.org.models import OrgState

    from plaza.sim.territory_state import Territory

    org, terr = state.sub(OrgState), state.sub(Territory)
    if _MEMO and _MEMO[0][0] is org and _MEMO[0][1] is terr:
        return _MEMO[0][2]
    out = member_plazas(state)
    _MEMO[:] = [(org, terr, out)]
    return out


@dataclass(frozen=True, slots=True)
class CorruptionRelief:
    """Police reach's heat relief: `heat_relief` points a month off each site and member
    record in the plaza (`heat.HeatRelief`)."""

    source: str = CORRUPTION

    def relief(self, state: CoreState, data: GameData, record: HeatRecord) -> int:
        if record.level not in ("site", "person") or not any_relief(state, "heat_relief"):
            return 0
        if record.level == "site":
            return relief_at(state, venue(state, "site", record.target_id), "heat_relief")
        plaza = _member_plazas_memo(state).get(record.target_id)
        return relief_at(state, plaza, "heat_relief")
