"""PL-M17: the `delegator` balance player (brief sub-task 14; TST §40.10 adapted).

`Delegator` plays the cautious strategy to December 2007. In January 2008 it fills the four
seats with the members whose shown fit is best, automates every area (Automate everything),
then spreads the areas over at least `SPREAD` owners; each January it gives any area left
without an owner again, after filling any seat left empty. Otherwise its only own actions
are answers to proposals: it approves one whose shown case is positive (its price is within
`AFFORD_SHARE` of the dirty cash on hand, and it removes no seat holder or area owner) and
declines the rest.

The variants read the targets' contrasts:

- `DelegatorWeak` and `DelegatorStrong` set every owner's TRUE area attributes to 8 or 15 when
  the areas are given (T-M17-2). This is a balance-only tool, as in TST's decision 14: it
  writes the attributes the area's weights read, so the true score is exactly that number. The
  game never does this.
- `DelegatorOne` gives every area to one owner, the second-in-command (T-M17-3).

The constants are tunable-exempt: they describe a player, not the game.
"""

from __future__ import annotations

from dataclasses import replace
from typing import ClassVar, Final

from simcore.people.models import AttrSet, Person, Personality, Skills

from plaza.balance.strategies import Cautious
from plaza.sim.actions import Promote
from plaza.sim.automation import owners as own
from plaza.sim.automation.actions import AnswerProposal, AutomateAll, SetAreaOwner
from plaza.sim.automation.state import Automation, Proposal
from plaza.sim.books import cash
from plaza.sim.members import Members
from plaza.sim.org_actions import AppointSeat
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import SECOND_IN_COMMAND, root_leader

MONTHS_PER_YEAR: Final = 12  # tunable-exempt: the calendar
AUTOMATE_FROM: Final = 24  # tunable-exempt: January 2008, after two cautious years (brief 14)
SPREAD: Final = 4  # tunable-exempt: owners the areas are spread over, at least (brief 14)
REMOVALS: Final = ("cut_out", "expel", "vacate_seat")  # tunable-exempt: moves that remove one
AFFORD_SHARE: Final = 0.5  # tunable-exempt: a proposal's price within half the dirty cash
# The seats in filling order, each with the area whose weights rank its candidates
SEATS: Final = (
    (SECOND_IN_COMMAND, "recruitment"),
    ("head_of_security", "security"),
    ("head_of_logistics", "logistics"),
    ("chief_accountant", "laundering"),
)  # tunable-exempt


class Delegator(Cautious):
    """Cautious to December 2007; then everything automated, and proposals answered."""

    owner_score: ClassVar[float | None] = None  # None: the owners as they are
    one_owner: ClassVar[bool] = False

    def before_turn(self) -> None:
        if self.state.turn < AUTOMATE_FROM:
            super().before_turn()
            return
        if self.state.turn == AUTOMATE_FROM:
            self.automate()
        elif self.state.turn % MONTHS_PER_YEAR == 0 or self.ownerless():
            # each January, and in any month an area has lost its owner (PL-M20b: the digest and
            # the Automation screen show it; until then it waited for January)
            self.reautomate()
        self.answer_proposals()

    # --- automating --------------------------------------------------------------------------

    def automate(self) -> None:
        self.fill_seats()
        if self.one_owner:
            self.give_all_to_one()
        else:
            self.attempt(AutomateAll())
            self.spread()
        if self.owner_score is not None:
            self.set_owner_scores(self.owner_score)

    def ownerless(self) -> bool:
        return len(self.owners()) < len(self.data.automation.areas)

    def reautomate(self) -> None:
        self.fill_seats()  # a seat left empty is filled again, as a delegating player would
        if self.one_owner:
            self.give_all_to_one()
        else:
            self.attempt(AutomateAll())
        if self.owner_score is not None:
            self.set_owner_scores(self.owner_score)

    def _ranked(self, area_key: str) -> list[int]:
        area = next(a for a in self.data.automation.areas if a.key == area_key)
        people = self.state.sub(Members).active_ids(PLAYER_ORG_ID)
        leader = root_leader(self.state)
        ranked = [
            (-own.shown_rank(self.state, self.data, area, pid), pid)
            for pid in people
            if pid != leader
        ]
        return [pid for _r, pid in sorted(ranked)]

    def fill_seats(self) -> None:
        staff = self.state.sub(Members).active_ids(PLAYER_ORG_ID)
        held = {own.seat_of(self.state, pid): pid for pid in staff}
        seated = {pid for seat, pid in held.items() if seat is not None}
        for seat, area in SEATS:
            if seat in held:
                continue
            free = [pid for pid in self._ranked(area) if pid not in seated]
            for pid in free:
                if self.attempt(AppointSeat(seat, pid)):
                    seated.add(pid)
                    break
            else:  # PL-M20b: nobody free has the rank, so the best fit is promoted to it
                if (
                    free
                    and self.attempt(Promote(free[0]))
                    and self.attempt(AppointSeat(seat, free[0]))
                ):
                    seated.add(free[0])

    def owners(self) -> dict[str, int]:
        return {
            s.key: s.owner_id for s in self.state.sub(Automation).areas if s.owner_id is not None
        }

    def spread(self) -> None:
        """Move areas off an owner of two or more to another eligible member until the areas
        have `SPREAD` owners (or no one else may take one)."""
        for area in self.data.automation.areas:
            owners = self.owners()
            if len(set(owners.values())) >= SPREAD:
                return
            mine = owners.get(area.key)
            if mine is None or list(owners.values()).count(mine) < 2:
                continue
            taken = set(owners.values())
            for pid in self._ranked(area.key):
                if pid in taken or own.owner_kind(self.state, self.data, area, pid) is None:
                    continue
                if self.attempt(SetAreaOwner(area.key, pid)):
                    break

    def give_all_to_one(self) -> None:
        staff = self.state.sub(Members).active_ids(PLAYER_ORG_ID)
        second = next(
            (pid for pid in staff if own.seat_of(self.state, pid) == SECOND_IN_COMMAND), None
        )
        if second is None:
            self.attempt(AutomateAll())
            return
        for area in self.data.automation.areas:
            self.attempt(SetAreaOwner(area.key, second))

    def set_owner_scores(self, score: float) -> None:
        """The balance-only tool: every owner's TRUE attributes the area weights read set to
        `score` (both the area's weights and, for a seat holder, the seat's)."""
        members = self.state.sub(Members)
        keys: dict[int, set[str]] = {}
        for area in self.data.automation.areas:
            setting = self.state.sub(Automation).setting(area.key)
            if setting.owner_id is None:
                continue
            weights = own._weights(self.state, self.data, area, setting.owner_id)
            keys.setdefault(setting.owner_id, set()).update(weights)
        people = []
        for p in members.people:
            people.append(_with_attributes(p, keys[p.id], score) if p.id in keys else p)
        self.state = self.state.with_sub(replace(members, people=tuple(people)))

    # --- proposals ---------------------------------------------------------------------------

    def answer_proposals(self) -> None:
        for p in self.state.sub(Automation).waiting():
            self.attempt(AnswerProposal(p.id, approve=self.positive(p)))

    def positive(self, p: Proposal) -> bool:
        """The shown case is positive: the price is within `AFFORD_SHARE` of the dirty cash on
        hand, and a member it would remove holds no seat and owns no area."""
        if p.action_kind in REMOVALS:
            pid = dict(p.params).get("person_id")
            if pid in self.owners().values() or (
                isinstance(pid, int) and own.seat_of(self.state, pid) is not None
            ):
                return False
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        return p.commitment_cents <= dirty * AFFORD_SHARE


def _with_attributes(person: Person, keys: set[str], score: float) -> Person:
    def items(attrs: AttrSet) -> tuple[tuple[str, float], ...]:
        return tuple((k, score if k in keys else v) for k, v in attrs.items)

    return replace(
        person,
        skills=Skills(items(person.skills)),
        personality=Personality(items(person.personality)),
    )


class DelegatorWeak(Delegator):
    owner_score = 8.0  # tunable-exempt: T-M17-2's weak owners (brief question 4)


class DelegatorStrong(Delegator):
    owner_score = 15.0  # tunable-exempt: T-M17-2's strong owners


class DelegatorOne(Delegator):
    one_owner = True  # T-M17-3: one owner for all five areas


DELEGATORS: Final = {
    "delegator": Delegator,
    "delegator_weak": DelegatorWeak,
    "delegator_strong": DelegatorStrong,
    "delegator_one": DelegatorOne,
}
