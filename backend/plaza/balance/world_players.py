"""PL-M14b's two players for the wider world, as readings for PL-M20 (no band).

- `CorridorsPlayer` (on `Importer`): works its way to the Pacific and the Andean regions, plaza
  by plaza. From `START` it keeps one crew, topped up each month, at the next plaza of the
  shortest path from what it holds to its goal, and fights whoever holds it, with a share of its
  cash spent on its wars each month: without that spending no version of it reached a new
  region in more than 1 of 8 games by December 2016.
- `Exporter` (on `Importer`): from `START`, once it has the members, it opens the maritime
  route from Santo Domingo to Algeciras and the cash run back, crews both, and has its cocaine
  landed at Santo Domingo; the rest of its trade goes on as the importer's.

Neither is in `STRATEGIES`, so no v1 row reads them. Their numbers describe a player, not the
game (tunable-exempt)."""

from __future__ import annotations

from collections import deque
from typing import ClassVar, Final

from simcore.org.models import OrgState

from plaza.balance.strategies import Importer
from plaza.sim.books import cash
from plaza.sim.conflict_actions import SetWarIntensity, SetWarSpending
from plaza.sim.conflict_state import Conflict
from plaza.sim.data_models import GameData
from plaza.sim.imports import lane_terms
from plaza.sim.logistics_actions import OpenRouteAction, SetRouteCash
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import active_units
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory

SANTO_DOMINGO: Final = "santo_domingo"
TO_EUROPE: Final = 16  # tunable-exempt: corridors.yaml, Santo Domingo to Algeciras
CASH_BACK: Final = 20  # tunable-exempt: corridors.yaml, the cash run from Algeciras


def world_path(data: GameData, start: tuple[int, ...], goal: int) -> tuple[int, ...]:
    """The shortest path over the whole world map from any of `start` to `goal`, without the
    start (ties by plaza id); empty when it is held."""
    back: dict[int, int | None] = dict.fromkeys(sorted(start))
    queue = deque(back)
    while queue:
        here = queue.popleft()
        if here == goal:
            path = []
            at: int | None = here
            while at is not None and back[at] is not None:
                path.append(at)
                at = back[at]
            return tuple(reversed(path))
        for n in sorted(data.regions.neighbours(here)):
            if n not in back:
                back[n] = here
                queue.append(n)
    return ()


class CorridorsPlayer(Importer):
    """See the module docstring."""

    START: ClassVar[int] = 1  # tunable-exempt: February 2006, as the practice save's
    CREW_SIZE: ClassVar[int] = 10  # tunable-exempt: the practice save's crew
    CREW_START: ClassVar[int] = 4  # tunable-exempt: and the members it starts with
    GOALS: ClassVar[tuple[str, ...]] = ("manzanillo", "guayaquil", "callao")  # tunable-exempt
    INTENSITY: ClassVar[str] = "open_conflict"  # tunable-exempt
    WAR_SHARE: ClassVar[int] = 6  # tunable-exempt: a sixth of its cash a month to its wars
    unit: int | None = None
    campaign_turn: int | None = None  # when its crew first set out (PL-M20: T-M20-5)

    def next_plaza(self) -> int | None:
        held = self.state.sub(Territory).held_ids()
        ids = {p.key: p.id for p in self.data.world.plazas}
        for goal in self.GOALS:
            if ids[goal] not in held:
                path = world_path(self.data, held, ids[goal])
                return path[0] if path else None
        return None

    def crew_claim(self) -> None:
        """Its members go to its one campaign, not to yearly claims."""

    def moves(self) -> None:
        super().moves()
        target = self.next_plaza()
        if self.state.turn < self.START or target is None:
            return
        org = self.state.sub(OrgState)
        if self.unit is None or self.unit not in {u.id for u in active_units(self.state)}:
            unit = org.next_unit_id
            if len(self.root_free()) < self.CREW_START:
                return
            if not self.attempt(CreateUnit("crew", "Campaign crew")):
                return
            self.unit = unit
        size = sum(m.unit_id == self.unit for m in org.members)
        for pid in sorted(self.root_free(), reverse=True)[: max(0, self.CREW_SIZE - size)]:
            self.attempt(MoveMember(pid, self.unit))
        moved = self.state.sub(Territory).plaza_of_unit(self.unit) != target and self.attempt(
            AssignUnit(self.unit, target)
        )
        if moved and self.campaign_turn is None:
            self.campaign_turn = self.state.turn
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        most = self.data.balance.conflict.max_spending_cents
        spend = max(0, min(most, dirty // self.WAR_SHARE))
        for w in self.state.sub(Conflict).wars:
            side = w.side_of(PLAYER_ORG_ID)
            if not w.active or side is None:
                continue
            if w.intensity(side) != self.INTENSITY:
                self.attempt(SetWarIntensity(w.id, self.INTENSITY))
            if w.spending(side) != spend:
                self.attempt(SetWarSpending(w.id, spend))


class Exporter(Importer):
    """See the module docstring."""

    START: ClassVar[int] = 24  # tunable-exempt: January 2008
    MEMBERS: ClassVar[int] = 20  # tunable-exempt: both routes' crews and its v1 trade

    def exporting(self) -> bool:
        return self.state.sub(Logistics).route(TO_EUROPE) is not None

    def prepare(self) -> None:
        super().prepare()
        members = self.state.sub(Members).active_ids(PLAYER_ORG_ID)
        if self.exporting() or self.state.turn < self.START or len(members) < self.MEMBERS:
            return
        if self.attempt(OpenRouteAction(TO_EUROPE)) and self.attempt(OpenRouteAction(CASH_BACK)):
            self.attempt(SetRouteCash(CASH_BACK, True))

    def _choices(self) -> list[tuple[int, int, str, int]]:
        """Once it exports, every purchase lands at Santo Domingo."""
        if not self.exporting():
            return super()._choices()
        out = []
        for lane in self.data.catalogue.import_lanes:
            if SANTO_DOMINGO in lane.plazas:
                plaza = self.data.world.plaza(SANTO_DOMINGO)
                assert plaza is not None
                terms = lane_terms(self.state, self.data, lane, SANTO_DOMINGO)
                out.append((terms.toll_bp, terms.transit_months, lane.key, plaza.id))
        return sorted(out)

    def _toll_bp(self, choice: tuple[int, int, str, int]) -> int:
        return choice[0]


WORLD_PLAYERS: Final[dict[str, type[Importer]]] = {
    "corridors": CorridorsPlayer,
    "exporter": Exporter,
}
