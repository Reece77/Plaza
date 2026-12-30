"""PL-M15's reference players: the five strategies with a sit-down overlay, and `importer`
with a council, lobbying by word or at sit-downs. Readings for PL-M20, not targets.

The overlay reads only what the Sit-downs screen shows (`sitdowns_view`): who can be sat down
with, the steps and the answers. It sits down with a rival at war, a supplier or producer it
already buys from and a rival whose toll it pays; asks for the second step first, takes the
first if that is refused, and closes on what stands.
"""

from __future__ import annotations

from typing import Any, ClassVar, Final

from plaza.balance.game import Game
from plaza.balance.strategies import STRATEGIES, Importer
from plaza.sim.actions import Promote
from plaza.sim.council import rank_at_least
from plaza.sim.council_actions import AppointHolder, Lobby
from plaza.sim.council_state import NO_VOTE, Council
from plaza.sim.imports_state import Imports
from plaza.sim.members import Members
from plaza.sim.sitdowns.actions import CloseSitdown, OpenSitdown, SitdownRound
from plaza.sim.sitdowns.state import COUNCIL, PRODUCER, SUPPLIER, TOLL, TRUCE
from plaza.sim.sitdowns.views import CounterpartView, SitDownView, sitdowns_view
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory

FIRST_ASK: Final = 1  # tunable-exempt: the second step
WANTED: Final = ("tribute", "expansion")  # the motions the leader opens and wants passed


class SitdownOverlay(Game):
    """The sit-down behaviour, mixed in before a strategy."""

    ABOUT: ClassVar[tuple[str, ...]] = (TRUCE, SUPPLIER, PRODUCER, TOLL)
    ASK: ClassVar[int] = FIRST_ASK  # the step it asks for first

    def before_turn(self) -> None:
        super().before_turn()
        if self.active:
            self.sitdown_moves()

    def sitdown_moves(self) -> None:
        view = sitdowns_view(self.state, self.data)
        for c in view.counterparts:
            if c.open and self.sits_with(c):
                self.sit(c)

    def sits_with(self, c: CounterpartView) -> bool:
        if c.about not in self.ABOUT:
            return False
        if c.about == SUPPLIER:
            supplier = self.state.sub(Supply).supplier(c.subject_id)
            return supplier is not None and supplier.months_ordered > 0
        if c.about == PRODUCER:
            producer = self.state.sub(Imports).producer(c.subject_id)
            return producer is not None and producer.lots_bought > 0
        return True

    def sit(self, c: CounterpartView) -> None:
        if not self.attempt(OpenSitdown(c.about, c.subject_id, c.member_id)):
            return  # too little energy left, or an earlier sit-down changed the month
        for ask in range(self.ASK, -1, -1):
            now = self._table()
            if now is None or any(s.standing for s in now.steps):
                break
            self.attempt(self._round(now, ask))
        if self._table() is not None:
            self.attempt(CloseSitdown())

    def _table(self) -> SitDownView | None:
        return sitdowns_view(self.state, self.data).current

    def _round(self, now: SitDownView, ask: int) -> SitdownRound:
        """Respect, and a reason while there is one not yet named."""
        fact = next((f.index for f in now.facts if not f.named), None)
        moves = ("respect",) if fact is None else ("respect", "reason")
        return SitdownRound(moves, fact, ask)


class SparingOverlay(SitdownOverlay):
    """The same bargaining, held back: at most one sit-down in `EVERY` months, on whatever it
    has gone longest without bargaining over. The eager overlay's leader draws the heat of
    several a month (`heat.leader.sitdown_bp`), which no sensible player would take on."""

    EVERY: ClassVar[int] = 3  # tunable-exempt: months between sit-downs

    def setup(self) -> None:
        super().setup()
        self.last_turn = -self.EVERY
        self.last_about: dict[str, int] = {}

    def sitdown_moves(self) -> None:
        turn = self.state.turn
        if turn - self.last_turn < self.EVERY:
            return
        view = sitdowns_view(self.state, self.data)
        found = [c for c in view.counterparts if c.open and self.sits_with(c)]
        if not found:
            return
        c = min(found, key=lambda c: self.last_about.get(c.about, -1))  # the list's order on ties
        self.sit(c)
        self.last_turn = self.last_about[c.about] = turn


class CouncilImporter(Importer):
    """The importer with a holder in every held plaza that may have one, who lobbies for its own
    motions by word. (`cautious` holds no plaza but its home, so it never has a
    council.) A holder must be of rank, so it promotes one member at a time."""

    def before_turn(self) -> None:
        super().before_turn()
        if self.active:
            self.appoint()
            self.lobby()

    def appoint(self) -> None:
        council, terr = self.state.sub(Council), self.state.sub(Territory)
        for hold in terr.holds:
            if not hold.held or hold.plaza_id == terr.home_plaza_id:
                continue
            if council.holder_at(hold.plaza_id) is None:
                person = self._candidate()
                if person is not None:
                    self.attempt(AppointHolder(hold.plaza_id, person))

    def _candidate(self) -> int | None:
        members, council = self.state.sub(Members), self.state.sub(Council)
        rank = self.data.balance.council.holder_min_rank
        me = player_person(self.state)
        free = [
            p
            for p in members.active_ids(PLAYER_ORG_ID)
            if p != me and self.state.sub(Council).holder(p) is None
        ]
        for pid in free:
            person = members.person(pid)
            if person is not None and rank_at_least(self.data, person.level, rank):
                return pid
        if free and council.standing == "leader":
            self.attempt(Promote(free[0]))
        return None

    def seats(self) -> list[tuple[int, int]]:
        council = self.state.sub(Council)
        return [
            (m.id, s.person_id)
            for m in council.open_motions()
            if m.kind in WANTED
            for s in council.seats_of(m.id)
            if s.fixed == NO_VOTE
        ]

    def lobby(self) -> None:
        for motion_id, person_id in self.seats():
            self.attempt(Lobby(motion_id, person_id, "sitdown"))


class CouncilSitdowns(SitdownOverlay, CouncilImporter):
    """The same player, which lobbies at sit-downs instead and sits down with no one else."""

    ABOUT: ClassVar[tuple[str, ...]] = (COUNCIL,)

    def sits_with(self, c: CounterpartView) -> bool:
        return c.about == COUNCIL and (c.subject_id, c.member_id) in self.seats()

    def lobby(self) -> None:
        """At sit-downs only (`sitdown_moves`)."""


PLAIN: Final = ("cautious", "aggressive", "launderer", "warlord", "importer")
WORD: Final = "importer/council-word"
SAT: Final = "importer/council-sat"


def _with(overlay: type[Game], name: str) -> Any:
    base: Any = STRATEGIES[name]
    return type(f"{base.__name__}{overlay.__name__}", (overlay, base), {})


SITDOWN_PLAYERS: Final[dict[str, Any]] = {
    **{f"{name}/sitdowns": _with(SitdownOverlay, name) for name in PLAIN},
    **{f"{name}/sparing": _with(SparingOverlay, name) for name in PLAIN},
    WORD: CouncilImporter,
    SAT: CouncilSitdowns,
}
