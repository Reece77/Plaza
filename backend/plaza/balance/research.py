"""PL-M11: the `researcher` balance player (brief sub-task 10).

`Researcher` plays the cautious strategy. From January 2007 it keeps at most one project
running in every branch: for each branch with nothing running it wants the cheapest node it
may start (in data order on a tie) among those a sensible player buys, a node whose effects
reach what it sells and that costs at most a quarter of its last twelve months' sales. The
researcher is the idle member whose shown skill in the branch is best (the midpoint of the
revealed range). A project is funded as a sensible player funds it: it is the last of the
planner's wants, granted only when the cash at home covers its whole cost after pay, bills,
the buffer and every other want, and a running project's unpaid cost stays reserved until it
completes. It never borrows to research.

The constants are tunable-exempt: they describe a player, not the game.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Final

from plaza.balance.planner import Want
from plaza.balance.players import Move
from plaza.balance.strategies import Cautious, Strategy
from plaza.sim.research.actions import StartResearch
from plaza.sim.research.config import Node
from plaza.sim.research.projects import can_start
from plaza.sim.research.state import BP, Research
from plaza.sim.research.views import research_view
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply_state import Supply

RESEARCH_FROM: Final = 12  # tunable-exempt: January 2007 (brief sub-task 10)
SALES_KEYS: Final = frozenset(  # tunable-exempt: the keys that reach what the player sells
    {
        "site.output",
        "site.quality_ceiling",
        "route.capacity",
        "route.theft",
        "route.delay",
        "route.seizure",
        "site.heat",
    }
)
PAYBACK_SHARE_BP: Final = 2500  # tunable-exempt: a node costs at most a quarter of a year's sales


class ResearchOverlay(Strategy):
    """The research behaviour, mixed in before a strategy (PL-M20): its play, plus one
    research project per branch from January 2007, paid from spare cash only."""

    def setup(self) -> None:
        super().setup()
        self.sales: list[int] = []  # each month's sales, cents (the Markets screen's)

    def prepare(self) -> None:
        super().prepare()
        last = self.state.turn - 1
        markets = self.state.sub(Supply).markets
        self.sales = [*self.sales, sum(m.revenue_cents for m in markets if m.turn == last)][-12:]

    def worth(self, node: Node) -> bool:
        """A node a sensible player buys: it reaches sales, and a year's sales recoup it."""
        reaches = any(m.key in SALES_KEYS for m in node.modifiers)
        return reaches and node.project_cost()[0] * BP <= sum(self.sales) * PAYBACK_SHARE_BP

    def reserves(self) -> tuple[Want, ...]:
        tree = self.data.research
        running: list[Want] = []
        for p in self.state.sub(Research).projects_of(PLAYER_ORG_ID):
            node = tree.by_key(p.node)
            if p.active and node is not None:
                running.append(Want(f"research:{p.node}", node.project_cost()[0] - p.paid_cents))
        return (*super().reserves(), *running)

    def wants(self) -> list[Move]:
        out = super().wants()
        if self.state.turn < RESEARCH_FROM:
            return out
        return [*out, *self.research_moves()]

    def research_moves(self) -> list[Move]:
        tree = self.data.research
        research = self.state.sub(Research)
        out: list[Move] = []
        for branch in tree.branches:
            if research.active_in(PLAYER_ORG_ID, branch.key) is not None:
                continue
            nodes = [
                n
                for n in tree.of_branch(branch.key)
                if n.researchable
                and self.worth(n)
                and can_start(self.state, self.data, PLAYER_ORG_ID, n).ok
            ]
            if nodes:
                node = min(nodes, key=lambda n: (n.project_cost()[0], n.id))
                want = Want(f"research:{node.key}", node.project_cost()[0])
                out.append((want, self._start(node)))
        return out

    def _start(self, node: Node) -> Callable[[], None]:
        def run() -> None:
            idle = [
                (max((s.lo + s.hi) / 2 for s in m.skills if s.branch == node.branch), -m.id, m.id)
                for m in research_view(self.state, self.data).members
                if m.researching is None
            ]
            pick = max(idle, default=None)
            self.attempt(StartResearch(node.key, None if pick is None else pick[2]))

        return run


class Researcher(ResearchOverlay, Cautious):
    """PL-M11's researcher: the overlay on cautious play."""
