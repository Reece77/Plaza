"""PL-M18: the balance players of the leader's life (brief sub-task 18; ADR PL-0021).

- `CautiousFamily` plays the cautious strategy with a partner and children at the default
  family time, brings in each adult heir as soon as one comes of age, and promotes each heir
  in the organisation one rank each January until holder rank, where the council can choose
  them (T-M18-2's first half and T-M18-4's dynasty runs, `DynastyFamily`).
- `AggressiveNeglect` plays the aggressive strategy with a partner and no family time
  (T-M18-2's second half: a stressed leader who gives the family nothing).
- `DelegatorCautious` is PL-M17's delegator with every owner set cautious whenever the areas
  are given (T-M18-5).

The constants are tunable-exempt: they describe a player, not the game.
"""

from __future__ import annotations

from plaza.balance.delegation import Delegator
from plaza.balance.strategies import Aggressive, Cautious
from plaza.sim.actions import Promote
from plaza.sim.automation.actions import SetOwnerTemper
from plaza.sim.automation.state import CAUTIOUS, Automation
from plaza.sim.council import rank_at_least
from plaza.sim.family.heirs import heir_ids
from plaza.sim.family.state import NEVER, Family
from plaza.sim.leader.actions import BringInHeir, SetFamilyTime
from plaza.sim.members import Members


class CautiousFamily(Cautious):
    """The cautious strategy with a family, bringing in each adult heir."""

    family = "partner_children"

    def before_turn(self) -> None:
        super().before_turn()
        fam = self.state.sub(Family)
        for heir in fam.adult_heirs():
            if heir.joined_turn == NEVER:
                self.attempt(BringInHeir(heir.index))
        if self.state.turn % 12 == 0:  # tunable-exempt: each January, one rank a year
            self.raise_heirs()

    def raise_heirs(self) -> bool:
        """Each heir below holder rank promoted one rank; True while one was."""
        rank = self.data.balance.council.holder_min_rank
        members = self.state.sub(Members)
        raised = False
        for pid in heir_ids(self.state):
            person = members.person(pid)
            if person is not None and not rank_at_least(self.data, person.level, rank):
                raised = self.attempt(Promote(pid)) or raised
        return raised


class DynastyFamily(CautiousFamily):
    """T-M18-4 and T-M18-6: the family player to December 2065. PL-M20b: it plays for the
    succession, as someone who chose a dynasty would: each heir goes straight to holder rank,
    and two members of that rank are kept, so losing one never leaves nobody to succeed."""

    dynasty = True
    SUCCESSORS = 2  # tunable-exempt: a successor and a spare

    def before_turn(self) -> None:
        super().before_turn()
        while self.raise_heirs():
            pass


class AggressiveNeglect(Aggressive):
    """The aggressive strategy with a partner and no family time."""

    family = "partner"

    def setup(self) -> None:
        super().setup()
        self.attempt(SetFamilyTime(0))


class DelegatorCautious(Delegator):
    """PL-M17's delegator, every owner cautious."""

    def automate(self) -> None:
        super().automate()
        self.cautious_owners()

    def reautomate(self) -> None:
        super().reautomate()
        self.cautious_owners()

    def cautious_owners(self) -> None:
        auto = self.state.sub(Automation)
        for pid in sorted({a.owner_id for a in auto.areas if a.owner_id is not None}):
            if auto.temper_of(pid) != CAUTIOUS:
                self.attempt(SetOwnerTemper(pid, CAUTIOUS))
