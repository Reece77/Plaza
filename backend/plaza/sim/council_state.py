"""The council sub-state (PL-M6; ADR PL-0007): plaza holders and their confidence, the
holders' months, the tribute rule and the expansion mandate, the agenda's motions and each
seat's part in them, challenges, splinters and the player's standing. Rules live in
`plaza.sim.council`; this module only holds the records, so `plaza.sim.state` can register it
without importing the rules. Every tuple is sorted by its key; every field is a plain value,
so each record is one table row.

A holder's confidence lives here, not in a stored sim-core `Body`: the body is built from the
seated holders whenever the council counts or votes (`plaza.sim.council.council_body`), so
there is one copy of each number.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

NEVER: Final = -1  # tunable-exempt: a turn field that has not happened
NO_VOTE: Final = -1  # tunable-exempt: a seat's vote or fixed vote not given
LEADER: Final = "leader"
HOLDER: Final = "holder"

type Standing = Literal["leader", "holder"]
type MotionKind = Literal["tribute", "expansion", "remove_leader", "break_alliance"]  # PL-M7b
type MotionStatus = Literal["open", "passed", "failed"]
type ChallengeStatus = Literal["open", "survived", "deposed", "split"]


@dataclass(frozen=True, slots=True)
class PlazaHolder:
    """A member who holds a plaza for the organisation (Reece's decision 1). `weight` is fixed
    when the agenda opens (Reece's decision 5). The `last_*` fields record the last council
    phase's confidence step and tribute for display and Explain; `last_after` is the value the
    step left, so shocks since then (lobbying, claims beyond the mandate) show apart."""

    plaza_id: int
    person_id: int
    since_turn: int
    confidence: float
    seated: bool = False
    weight: int = 0
    last_turn: int = NEVER
    last_before: float = 0.0
    last_target: float = 0.0
    last_after: float = 0.0
    t_earnings: float = 0.0
    t_fairness: float = 0.0
    t_losses: float = 0.0
    t_relationship: float = 0.0
    t_appointed: float = 0.0
    t_heat: float = 0.0
    t_background: float = 0.0
    share_12_cents: int = 0  # the holder's share over the months counted (up to 12)
    expected_12_cents: int = 0  # the expected share over the same months
    months_counted: int = 0
    lost_12: int = 0  # members working their plaza lost in 12 months
    owed: int = 0  # members working their plaza owed pay
    loyalty_lo: int = 0  # the holder's loyalty as revealed (1-20)
    loyalty_hi: int = 0
    relationship_label: str = ""  # PL-M10c: the holder's pair with the leader, as the step read it
    earnings_cents: int = 0  # the last month's plaza earnings, share and tribute
    share_cents: int = 0
    tribute_cents: int = 0
    rate_bp: int = 0


@dataclass(frozen=True, slots=True)
class HolderMonth:
    """One month of a holder's plaza: its earnings, the share they kept and members lost."""

    person_id: int
    turn: int
    plaza_id: int
    earnings_cents: int
    share_cents: int
    lost: int


@dataclass(frozen=True, slots=True)
class CouncilMotion:
    """A motion before the council (sim-core's `Motion`, with Plaza's proposal). `proposal` is
    a tribute rate in bp, a claim count, or (removal) unused; `standing` is the value kept if
    it fails."""

    id: int
    kind: MotionKind
    opened_turn: int
    proposal: int
    standing: int
    threshold_bp: int
    subject_id: int = 0  # the challenger of a removal motion
    status: MotionStatus = "open"
    yes_weight: int = 0
    no_weight: int = 0
    resolved_turn: int = NEVER


@dataclass(frozen=True, slots=True)
class MotionSeat:
    """A seat's part in one motion: its weight (fixed when the motion opened), the lobbying it
    received, a fixed vote (the challenger, or the player as a holder) and, once tallied, its
    vote and noise."""

    motion_id: int
    person_id: int
    weight: int
    paid: bool = False
    sitdown: bool = False
    fixed: int = NO_VOTE
    vote: int = NO_VOTE
    noise: float = 0.0


@dataclass(frozen=True, slots=True)
class Challenge:
    id: int
    challenger_id: int
    plaza_id: int
    opened_turn: int
    motion_id: int
    status: ChallengeStatus = "open"
    resolved_turn: int = NEVER
    split_chance_bp: int = 0


@dataclass(frozen=True, slots=True)
class Splinter:
    """A crew that split away (ADR PL-0007 section 4): held as an unaligned splinter with its
    plaza until PL-M7 gives it a rival organisation."""

    id: int
    leader_id: int
    plaza_id: int
    members: int
    split_turn: int
    challenge_id: int


@dataclass(frozen=True, slots=True)
class WorkPlaza:
    """The plaza a member worked at the last council phase (so a loss is counted against the
    plaza's holder)."""

    person_id: int
    plaza_id: int


@dataclass(frozen=True, slots=True)
class FormerHolder:
    """A member removed from a plaza, with the confidence a later appointment starts from."""

    person_id: int
    confidence: float


@dataclass(frozen=True, slots=True)
class Council:
    holders: tuple[PlazaHolder, ...] = ()
    months: tuple[HolderMonth, ...] = ()
    motions: tuple[CouncilMotion, ...] = ()
    motion_seats: tuple[MotionSeat, ...] = ()
    challenges: tuple[Challenge, ...] = ()
    splinters: tuple[Splinter, ...] = ()
    work: tuple[WorkPlaza, ...] = ()
    former: tuple[FormerHolder, ...] = ()
    started: bool = False
    rate_bp: int = 0
    rate_set_turn: int = NEVER
    mandate: int = 0
    mandate_year: int = 0
    claims_year: int = 0
    claims: int = 0
    months_low: int = 0
    standing: Standing = "leader"
    leader_id: int = 0  # the council's leader: the player, or the challenger who deposed them
    purse_cents: int = 0  # the player's share as a holder, in D1400_holder_purse
    sitdowns_used: int = 0
    next_motion_id: int = 1
    next_challenge_id: int = 1
    next_splinter_id: int = 1
    game_over: str = ""  # "no_successor" when succession found nobody

    # --- holders ---------------------------------------------------------------------------

    def holder_at(self, plaza_id: int) -> PlazaHolder | None:
        return next((h for h in self.holders if h.plaza_id == plaza_id), None)

    def holder(self, person_id: int) -> PlazaHolder | None:
        return next((h for h in self.holders if h.person_id == person_id), None)

    def seated(self) -> tuple[PlazaHolder, ...]:
        return tuple(sorted((h for h in self.holders if h.seated), key=lambda h: h.person_id))

    def put_holder(self, holder: PlazaHolder) -> Council:
        rest = [h for h in self.holders if h.plaza_id != holder.plaza_id]
        rest.append(holder)
        return replace(self, holders=tuple(sorted(rest, key=lambda h: h.plaza_id)))

    def drop_holder(self, plaza_id: int) -> Council:
        return replace(self, holders=tuple(h for h in self.holders if h.plaza_id != plaza_id))

    def months_of(self, person_id: int) -> tuple[HolderMonth, ...]:
        return tuple(m for m in self.months if m.person_id == person_id)

    # --- motions ---------------------------------------------------------------------------

    def motion(self, motion_id: int) -> CouncilMotion | None:
        return next((m for m in self.motions if m.id == motion_id), None)

    def open_motions(self) -> tuple[CouncilMotion, ...]:
        return tuple(m for m in self.motions if m.status == "open")

    def seats_of(self, motion_id: int) -> tuple[MotionSeat, ...]:
        return tuple(s for s in self.motion_seats if s.motion_id == motion_id)

    def put_motion(self, motion: CouncilMotion) -> Council:
        rest = [m for m in self.motions if m.id != motion.id]
        rest.append(motion)
        return replace(self, motions=tuple(sorted(rest, key=lambda m: m.id)))

    def put_seat(self, seat: MotionSeat) -> Council:
        key = (seat.motion_id, seat.person_id)
        rest = [s for s in self.motion_seats if (s.motion_id, s.person_id) != key]
        rest.append(seat)
        return replace(
            self, motion_seats=tuple(sorted(rest, key=lambda s: (s.motion_id, s.person_id)))
        )

    def open_challenge(self) -> Challenge | None:
        return next((c for c in self.challenges if c.status == "open"), None)

    def put_challenge(self, challenge: Challenge) -> Council:
        rest = [c for c in self.challenges if c.id != challenge.id]
        rest.append(challenge)
        return replace(self, challenges=tuple(sorted(rest, key=lambda c: c.id)))

    def splinter_at(self, plaza_id: int) -> Splinter | None:
        return next((s for s in self.splinters if s.plaza_id == plaza_id), None)
