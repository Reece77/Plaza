"""PL-M20's reference players for the 30-year readings (sub-task 2). None is in `STRATEGIES`, so
no v1 row reads them; their numbers describe a player, not the game (tunable-exempt).

- `{strategy}/research`: PL-M11's research overlay on each strategy, richer by one rule: while
  heat is raised or worse, or it knows of an open case, it also buys concealment, security and
  finance nodes a year's sales recoup.
- `{strategy}/pushing`: the sparing sit-down overlay asking for the highest step first.
- `caribbean` (on `CorridorsPlayer`): the campaign by Veracruz and Colón to Cartagena, so it
  reaches the Andean region from the Caribbean side.
- `us_corridors` (on `CorridorsPlayer`): the campaign by the land border to Kansas City and
  Chicago, then to Baltimore and New York.
- `us_exporter` (on `Aggressive`): opens the two trucking routes from Juárez into the US Midwest
  and US East once it has the members to crew them."""

from __future__ import annotations

from typing import Any, ClassVar, Final

from plaza.balance.research import BP, PAYBACK_SHARE_BP, ResearchOverlay
from plaza.balance.sitdown_reference import SparingOverlay
from plaza.balance.strategies import HOT_BANDS, STRATEGIES, Aggressive
from plaza.balance.world_players import CorridorsPlayer
from plaza.sim.agency_state import Enforcement
from plaza.sim.heat_views import organisation_view
from plaza.sim.logistics_actions import OpenRouteAction
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.research.config import Node
from plaza.sim.state import PLAYER_ORG_ID


class RichResearch(ResearchOverlay):
    GUARDED: ClassVar[tuple[str, ...]] = ("concealment", "security", "finance")

    def pressed(self) -> bool:
        """Heat raised or worse (the Heat screen), or a case it knows of (the Agency screen)."""
        if organisation_view(self.state, self.data, self.balances).band in HOT_BANDS:
            return True
        cases = self.state.sub(Enforcement).cases
        return any(c.open and c.discovered and c.kind != "rival" for c in cases)

    def worth(self, node: Node) -> bool:
        if super().worth(node):
            return True
        affordable = node.project_cost()[0] * BP <= sum(self.sales) * PAYBACK_SHARE_BP
        return affordable and node.branch in self.GUARDED and self.pressed()


class PushingOverlay(SparingOverlay):
    ASK: ClassVar[int] = 3  # tunable-exempt: the highest of the four steps


class CaribbeanPlayer(CorridorsPlayer):
    GOALS: ClassVar[tuple[str, ...]] = ("veracruz", "colon", "cartagena")  # tunable-exempt


class UsCorridorsPlayer(CorridorsPlayer):
    GOALS: ClassVar[tuple[str, ...]] = ("kansas_city", "chicago", "baltimore", "new_york")


class UsExporter(Aggressive):
    START: ClassVar[int] = 24  # tunable-exempt: January 2008, as `Exporter`'s
    MEMBERS: ClassVar[int] = 30  # tunable-exempt: crews for its v1 routes and these
    ROUTES: ClassVar[tuple[int, ...]] = (12, 13)  # tunable-exempt: corridors.yaml, to Chicago
    # and New York

    def prepare(self) -> None:
        super().prepare()
        members = self.state.sub(Members).active_ids(PLAYER_ORG_ID)
        if self.state.turn < self.START or len(members) < self.MEMBERS:
            return
        for route in self.ROUTES:
            if self.state.sub(Logistics).route(route) is None:
                self.attempt(OpenRouteAction(route))


def _with(overlay: type, name: str) -> Any:
    base: Any = STRATEGIES[name]
    return type(f"{base.__name__}{overlay.__name__}", (overlay, base), {})


V2_PLAYERS: Final[dict[str, Any]] = {
    **{f"{name}/research": _with(RichResearch, name) for name in STRATEGIES},
    **{f"{name}/pushing": _with(PushingOverlay, name) for name in ("aggressive", "importer")},
    "caribbean": CaribbeanPlayer,
    "us_corridors": UsCorridorsPlayer,
    "us_exporter": UsExporter,
}
