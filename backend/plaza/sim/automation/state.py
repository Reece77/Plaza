"""The `automation` sub-state (PL-M17; ADR PL-0017; TST formulas.md 40, PATTERN from TST
`backend/tst/sim/automation/models.py` at `47e366d9`).

- `areas`: one `AreaSetting` per area the player has touched, sorted by key. An area with no
  setting, or with `owner_id` None, is managed by the player ("Manage myself").
- `proposals`: what owners ask the player to approve, by id. The action waits as its kind and
  its fields (`params`), and is rebuilt by `plaza.sim.automation.moves` when approved.
- `months`: what each automated area did in each recent month (the digest's facts), by
  (turn, area).
- `records`: each owner's record, by (person, area, year): months, decisions, events answered,
  proposals and their outcomes. The area's KPIs over their time are read from the month-end
  snapshots by the API, not kept here.

The empty sub-state is the v1 game: nothing automated, nothing drawn, nothing written.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

type ParamValue = int | str | bool | None
type ProposalStatus = Literal["waiting", "approved", "declined", "expired", "failed"]

WAITING: Final = "waiting"
STEADY: Final = "steady"  # PL-M18: an owner's default temper
CAUTIOUS: Final = "cautious"  # PL-M18: holds production back at raised heat
TEMPERS: Final = (STEADY, CAUTIOUS)


@dataclass(frozen=True, slots=True)
class AreaSetting:
    """One area as the player set it on the Automation screen."""

    key: str
    owner_id: int | None = None  # None: Manage myself
    limit_cents: int = 0  # a decision at or above this becomes a proposal
    priority: int = 0  # lower runs first within an owner's energy
    answer_events: bool = True  # the owner answers routine events (TST 40.5)
    guardrails: tuple[tuple[str, int], ...] = ()  # (key, value), sorted; absent: the default
    given_turn: int = 0  # the month the current owner was given it

    @property
    def automated(self) -> bool:
        return self.owner_id is not None

    def rail(self, key: str, default: int) -> int:
        return next((v for k, v in self.guardrails if k == key), default)


@dataclass(frozen=True, slots=True)
class Proposal:
    """A move an owner asks the player to approve (TST 40.2): every one-off, and any ordinary
    decision whose commitment reaches the owner's limit."""

    id: int
    area: str
    owner_id: int
    turn: int  # the month it was made
    expires_turn: int  # it lapses as declined ("expired") at the start of this month
    action_kind: str
    params: tuple[tuple[str, ParamValue], ...]  # the action's fields, without `kind`
    commitment_cents: int
    one_off: bool
    text: str  # what the owner proposes, in Plaza's words
    status: ProposalStatus = "waiting"
    answered_turn: int | None = None

    @property
    def move(self) -> tuple[str, tuple[tuple[str, ParamValue], ...]]:
        """What counts as the same move for the cool-off."""
        return (self.action_kind, self.params)


@dataclass(frozen=True, slots=True)
class Line:
    """One line of what an owner did: shown in the digest."""

    text: str
    commitment_cents: int = 0
    kind: str = ""  # the action's kind (an event answer: "answer_event")


@dataclass(frozen=True, slots=True)
class AreaMonth:
    """One automated area's month, for the digest (TST 40.4)."""

    turn: int
    area: str
    owner_id: int
    decisions: int = 0
    committed_cents: int = 0
    proposals: tuple[int, ...] = ()  # ids made this month
    lines: tuple[Line, ...] = ()
    events_answered: tuple[int, ...] = ()  # event ids
    no_time: bool = False  # the owner's energy ran out before this area
    over_budget: bool = False  # the monthly cap stopped a decision


@dataclass(frozen=True, slots=True)
class OwnerRecord:
    """An owner's record in one area for one year (TST 40.3's visible record): shown, never
    the quality or a draw."""

    person_id: int
    area: str
    year: int  # the turn of the year's first month this record counts from
    months: int = 0
    decisions: int = 0
    proposals: int = 0
    approved: int = 0
    declined: int = 0
    expired: int = 0
    events_answered: int = 0


@dataclass(frozen=True, slots=True)
class Automation:
    areas: tuple[AreaSetting, ...] = ()
    proposals: tuple[Proposal, ...] = ()
    next_proposal_id: int = 1
    months: tuple[AreaMonth, ...] = ()
    records: tuple[OwnerRecord, ...] = ()
    # PL-M18: owners set cautious, by person id (absent: steady; ADR PL-0017 amendment)
    tempers: tuple[tuple[int, str], ...] = ()

    # --- areas ---

    def setting(self, key: str) -> AreaSetting:
        return next((a for a in self.areas if a.key == key), AreaSetting(key))

    def put_setting(self, setting: AreaSetting) -> Automation:
        rest = [a for a in self.areas if a.key != setting.key]
        return replace(self, areas=tuple(sorted([*rest, setting], key=lambda a: a.key)))

    def owner_of(self, key: str) -> int | None:
        return self.setting(key).owner_id

    def automated(self) -> tuple[AreaSetting, ...]:
        return tuple(a for a in self.areas if a.automated)

    def temper_of(self, person_id: int) -> str:
        """PL-M18: an owner's temper, "steady" (the default) or "cautious"."""
        return next((t for p, t in self.tempers if p == person_id), STEADY)

    def with_temper(self, person_id: int, temper: str) -> Automation:
        rest = [(p, t) for p, t in self.tempers if p != person_id]
        if temper != STEADY:
            rest.append((person_id, temper))
        return replace(self, tempers=tuple(sorted(rest)))

    def areas_of(self, person_id: int) -> tuple[str, ...]:
        return tuple(a.key for a in self.areas if a.owner_id == person_id)

    @property
    def any_automated(self) -> bool:
        return any(a.automated for a in self.areas)

    # --- proposals ---

    def proposal(self, proposal_id: int) -> Proposal | None:
        return next((p for p in self.proposals if p.id == proposal_id), None)

    def waiting(self) -> tuple[Proposal, ...]:
        return tuple(p for p in self.proposals if p.status == WAITING)

    def put_proposal(self, proposal: Proposal) -> Automation:
        rest = [p for p in self.proposals if p.id != proposal.id]
        return replace(self, proposals=tuple(sorted([*rest, proposal], key=lambda p: p.id)))

    def add_proposal(self, proposal: Proposal) -> Automation:
        made = replace(proposal, id=self.next_proposal_id)
        out = self.put_proposal(made)
        return replace(out, next_proposal_id=self.next_proposal_id + 1)

    # --- months and records ---

    def month(self, turn: int, area: str) -> AreaMonth | None:
        return next((m for m in self.months if m.turn == turn and m.area == area), None)

    def months_of(self, turn: int) -> tuple[AreaMonth, ...]:
        return tuple(m for m in self.months if m.turn == turn)

    def put_month(self, month: AreaMonth) -> Automation:
        rest = [m for m in self.months if (m.turn, m.area) != (month.turn, month.area)]
        return replace(self, months=tuple(sorted([*rest, month], key=lambda m: (m.turn, m.area))))

    def record(self, person_id: int, area: str, year: int) -> OwnerRecord:
        return next(
            (r for r in self.records if (r.person_id, r.area, r.year) == (person_id, area, year)),
            OwnerRecord(person_id, area, year),
        )

    def put_record(self, record: OwnerRecord) -> Automation:
        key = (record.person_id, record.area, record.year)
        rest = [r for r in self.records if (r.person_id, r.area, r.year) != key]
        out = sorted([*rest, record], key=lambda r: (r.person_id, r.area, r.year))
        return replace(self, records=tuple(out))
