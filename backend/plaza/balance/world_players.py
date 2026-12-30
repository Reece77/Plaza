"""PL-M14b's two players for the wider world, as readings for PL-M20 (no band).

- `CorridorsPlayer` (on `Importer`): works its way to the Pacific and the Andean regions, plaza
  by plaza along the shortest path. PL-M20: one campaign at a time. With `RESERVE_CENTS` in hand
  it sends a small crew at the next plaza and buys `ADVANTAGE` times the strength the War screen
  shows for whoever holds it (a man costs $5,000 a month and adds about half a point; $2,000 of
  spending adds one). It refuses truces while its cash carries the war, stays until it controls
  what it took, leaves that crew there and raises another.
- `Exporter` (on `Importer`): from `START`, once it has the members, it opens the maritime
  route from Santo Domingo to Algeciras and the cash run back, crews both, and has its cocaine
  landed at Santo Domingo; the rest of its trade goes on as the importer's.

Neither is in `STRATEGIES`, so no v1 row reads them. Their numbers describe a player, not the
game (tunable-exempt)."""

from __future__ import annotations

import math
from collections import deque
from typing import ClassVar, Final

from simcore.org.models import OrgState

from plaza.balance.strategies import Importer
from plaza.sim.books import cash
from plaza.sim.conflict import working_members
from plaza.sim.conflict_actions import SetWarIntensity, SetWarSpending
from plaza.sim.conflict_state import ATTACKER, DEFENDER, Conflict, War
from plaza.sim.conflict_views import HUNDREDTHS, shown_range
from plaza.sim.data_models import GameData
from plaza.sim.imports import lane_terms
from plaza.sim.logistics_actions import OpenRouteAction, SetRouteCash
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.rivals_state import Rivals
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
    CREW_START: ClassVar[int] = 4  # tunable-exempt: the free members a crew starts with
    WAR_CREW: ClassVar[int] = 4  # tunable-exempt: while it fights; money is most of its strength
    GARRISON: ClassVar[int] = 10  # tunable-exempt: while it claims or secures a plaza
    SECURE_BP: ClassVar[int] = 3000  # tunable-exempt: the control at which it moves on
    SECURE_MONTHS: ClassVar[int] = 6  # tunable-exempt: and the longest it waits for it
    GOALS: ClassVar[tuple[str, ...]] = ("manzanillo", "buenaventura")  # tunable-exempt
    INTENSITY: ClassVar[str] = "open_conflict"  # tunable-exempt
    PUSH_MONTHS: ClassVar[int] = 6  # tunable-exempt: all-out with this many months of it in cash
    ADVANTAGE: ClassVar[int] = 2  # tunable-exempt: times the rival's shown strength it buys
    WAR_SHARE: ClassVar[int] = 4  # tunable-exempt: at most a quarter of its cash a month
    RESERVE_CENTS: ClassVar[int] = 20_000_000  # tunable-exempt: $200,000 in hand to open a war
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

    def my_wars(self) -> list[tuple[War, str]]:
        wars = [(w, w.side_of(PLAYER_ORG_ID)) for w in self.state.sub(Conflict).wars if w.active]
        return [(w, side) for w, side in wars if side is not None]

    def rival_strength(self, war: War, side: str) -> float:
        """The most the War screen shows the other side may have on any one plaza."""
        other = DEFENDER if side == ATTACKER else ATTACKER
        rows = [shown_range(self.state, self.data, war, other, p)[1] for p in war.plazas]
        return max(rows, default=0) / HUNDREDTHS

    def accepts_truce(self) -> bool:
        """Only when its cash no longer carries the war."""
        return cash(self.balances, PLAYER_ORG_ID)[0] < self.RESERVE_CENTS // 2

    def securing(self) -> int | None:
        """The plaza its crew has taken and does not yet control well enough to leave."""
        terr = self.state.sub(Territory)
        here = None if self.unit is None else terr.plaza_of_unit(self.unit)
        hold = None if here is None else terr.hold(here)
        if here is None or hold is None or here not in terr.held_ids():
            return None
        waited = self.state.turn - hold.since_turn >= self.SECURE_MONTHS
        return None if waited or hold.control_bp >= self.SECURE_BP else here

    def moves(self) -> None:
        super().moves()
        self.campaign()
        self.fund_wars()

    def campaign(self) -> None:
        target = self.next_plaza()
        if self.state.turn < self.START or target is None:
            return
        terr = self.state.sub(Territory)
        if self.unit is None or self.unit not in {u.id for u in active_units(self.state)}:
            self.unit = self.new_crew()
        elif terr.plaza_of_unit(self.unit) in terr.held_ids() and self.securing() is None:
            # it leaves the crew that took the last plaza there, and raises another
            crew = self.new_crew()
            self.unit = self.unit if crew is None else crew
        if self.unit is None:
            return
        size = sum(m.unit_id == self.unit for m in self.state.sub(OrgState).members)
        fighting = any(side == ATTACKER for _w, side in self.my_wars())
        want = self.WAR_CREW if fighting else self.GARRISON
        for pid in sorted(self.root_free(), reverse=True)[: max(0, want - size)]:
            self.attempt(MoveMember(pid, self.unit))
        at = terr.plaza_of_unit(self.unit)
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        if self.securing() is not None or at == target or self.my_wars():
            return
        if dirty < self.RESERVE_CENTS and self.is_rivals(target):
            return
        if self.attempt(AssignUnit(self.unit, target)) and self.campaign_turn is None:
            self.campaign_turn = self.state.turn

    def is_rivals(self, plaza_id: int) -> bool:
        """Whether taking it means a war: a rival holds or claims it, or its region is unentered."""
        rivals = self.state.sub(Rivals).active()
        on_map = any(p.id == plaza_id for p in self.data.plazas.plazas)
        return not on_map or any(h.plaza_id == plaza_id for r in rivals for h in r.holdings)

    def new_crew(self) -> int | None:
        org = self.state.sub(OrgState)
        if len(self.root_free()) < self.CREW_START:
            return None
        unit = org.next_unit_id
        return unit if self.attempt(CreateUnit("crew", f"Campaign crew {unit}")) else None

    def fund_wars(self) -> None:
        """Each war at `INTENSITY`, or all-out while its cash carries that, with enough spending
        for `ADVANTAGE` times the rival's shown strength, within its monthly share of cash."""
        terms = self.data.balance.conflict
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        left = max(0, dirty // self.WAR_SHARE)
        for w, side in self.my_wars():
            men = sum(len(working_members(self.state, p)) for p in w.plazas)
            push = men * terms.intensities["all_out"].cost_cents * self.PUSH_MONTHS
            want = "all_out" if side == ATTACKER and dirty >= push else self.INTENSITY
            if w.intensity(side) != want:
                self.attempt(SetWarIntensity(w.id, want))
            points = math.ceil(self.ADVANTAGE * self.rival_strength(w, side)) * len(w.plazas)
            need = points * terms.strength.spending_unit_cents
            spend = min(need, left, terms.max_spending_cents)
            left -= spend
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
