"""What the player sees of the council (PL-M6 brief, sub-tasks 10, 12 and 13): members with
their confidence and tribute, the rule and mandate, months below the line and any challenge,
the agenda with predicted ranges, past meetings, splinters, and Explain on every member's
confidence, a holder's tribute and a motion's prediction.

Built only from displayed values (SC-0008): confidence and money are shown as they are;
loyalty and leadership as their revealed ranges; ambition and informant risk never appear.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.governance import CONFIDENCE_NEUTRAL
from simcore.state import CoreState

from plaza.sim.council import (
    ensure_council,
    expected_share_cents,
    is_player_holder,
    leader_id_of,
    live_weight,
    mean_confidence,
    name_of,
    penalised_plazas,
    plaza_name,
    predict,
    rank_at_least,
    year_of,
)
from plaza.sim.council_data import BP
from plaza.sim.council_state import (
    Council,
    CouncilMotion,
    PlazaHolder,
)
from plaza.sim.data_models import GameData
from plaza.sim.errors import CouncilRuleError, MotionNotFoundError, PersonNotFoundError
from plaza.sim.heat import council_heat_band
from plaza.sim.members import Members
from plaza.sim.sitdowns.effects import council_support
from plaza.sim.sitdowns.state import Sitdowns
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person
from plaza.sim.territory_state import Territory

PAST_MOTIONS: Final = 12  # tunable-exempt: how many resolved motions the screen lists

type ExplainUnit = Literal["points", "cents", "bp", "weight", "count"]


@dataclass(frozen=True, slots=True)
class CouncilExplainLine:
    label: str
    value: float
    unit: ExplainUnit


@dataclass(frozen=True, slots=True)
class CouncilExplain:
    """`how`: `add` when `lines` sum to `total`; `none` when they are the inputs of a total
    computed otherwise (a pass chance). `notes` are shown beside them, outside the sum."""

    subject: str
    kind: Literal["confidence", "tribute", "motion"]
    total: float
    unit: ExplainUnit
    how: Literal["add", "none"]
    lines: tuple[CouncilExplainLine, ...]
    notes: tuple[CouncilExplainLine, ...]


@dataclass(frozen=True, slots=True)
class MemberView:
    person_id: int
    name: str
    plaza_id: int
    plaza_name: str
    since_turn: int
    seated: bool
    is_player: bool
    weight: int
    confidence: float | None  # None for the player as a holder
    trend: float  # the last step's change
    share_12_cents: int
    expected_12_cents: int
    months_counted: int
    earnings_cents: int
    share_cents: int
    tribute_cents: int


@dataclass(frozen=True, slots=True)
class SeatView:
    person_id: int
    name: str
    weight: int
    confidence: float
    paid: bool
    sitdown: bool
    fixed: int
    vote: int
    chance_bp: int


@dataclass(frozen=True, slots=True)
class MotionView:
    id: int
    kind: str
    opened_turn: int
    proposal: int
    standing: int
    threshold_bp: int
    subject_id: int
    subject_name: str
    status: str
    yes_weight: int
    no_weight: int
    resolved_turn: int
    low_bp: int
    high_bp: int
    pass_bp: int
    seats: tuple[SeatView, ...]


@dataclass(frozen=True, slots=True)
class ChallengeView:
    id: int
    challenger_id: int
    challenger_name: str
    plaza_name: str
    opened_turn: int
    status: str
    resolved_turn: int
    motion_id: int


@dataclass(frozen=True, slots=True)
class SplinterView:
    id: int
    leader_name: str
    plaza_id: int
    plaza_name: str
    members: int
    split_turn: int


@dataclass(frozen=True, slots=True)
class Choice:
    id: int
    name: str


@dataclass(frozen=True, slots=True)
class CouncilView:
    standing: str
    leader_id: int
    leader_name: str
    rate_bp: int
    rate_set_turn: int
    min_rate_bp: int
    max_rate_bp: int
    step_bp: int
    mandate: int
    max_mandate: int
    claims_this_year: int
    max_seats: int
    seats_filled: int
    mean_confidence: float | None
    months_low: int
    low_months: int
    low_line: float
    purse_cents: int
    sitdowns_left: int
    payment_cents: int
    agenda_month: int
    meeting_month: int
    members: tuple[MemberView, ...]
    agenda: tuple[MotionView, ...]
    past: tuple[MotionView, ...]
    challenges: tuple[ChallengeView, ...]
    splinters: tuple[SplinterView, ...]
    appointable_plazas: tuple[Choice, ...]
    eligible_holders: tuple[Choice, ...]
    penalised_plaza_ids: tuple[int, ...]
    game_over: str


def _member(state: CoreState, data: GameData, h: PlazaHolder) -> MemberView:
    council = state.sub(Council)
    player = is_player_holder(council, h, player_person(state))
    return MemberView(
        person_id=h.person_id,
        name=name_of(state, h.person_id),
        plaza_id=h.plaza_id,
        plaza_name=plaza_name(data, h.plaza_id),
        since_turn=h.since_turn,
        seated=h.seated,
        is_player=player,
        weight=live_weight(council, h.person_id, state.turn, data.balance.council),
        confidence=None if player else h.confidence,
        trend=0.0 if player else h.last_after - h.last_before,
        share_12_cents=h.share_12_cents,
        expected_12_cents=h.expected_12_cents,
        months_counted=h.months_counted,
        earnings_cents=h.earnings_cents,
        share_cents=h.share_cents,
        tribute_cents=h.tribute_cents,
    )


def motion_view(state: CoreState, data: GameData, m: CouncilMotion) -> MotionView:
    council = state.sub(Council)
    seats = council.seats_of(m.id)
    if m.status == "open":
        pred = predict(state, data, m.id)
        low, high, passing, chances = pred.low_bp, pred.high_bp, pred.pass_bp, pred.chances_bp
        confidences = tuple(t.confidence for t in pred.terms)
    else:
        low = high = passing = 0
        chances = tuple(0 for _ in seats)
        confidences = tuple(CONFIDENCE_NEUTRAL for _ in seats)
    sitdowns = state.sub(Sitdowns)
    return MotionView(
        id=m.id,
        kind=m.kind,
        opened_turn=m.opened_turn,
        proposal=m.proposal,
        standing=m.standing,
        threshold_bp=m.threshold_bp,
        subject_id=m.subject_id,
        subject_name=name_of(state, m.subject_id) if m.subject_id else "",
        status=m.status,
        yes_weight=m.yes_weight,
        no_weight=m.no_weight,
        resolved_turn=m.resolved_turn,
        low_bp=low,
        high_bp=high,
        pass_bp=passing,
        seats=tuple(
            SeatView(
                person_id=s.person_id,
                name=name_of(state, s.person_id),
                weight=s.weight,
                confidence=conf,
                paid=s.paid,
                sitdown=s.sitdown or sitdowns.held_on(m.id, s.person_id),  # PL-M15
                fixed=s.fixed,
                vote=s.vote,
                chance_bp=chance,
            )
            for s, chance, conf in zip(seats, chances, confidences, strict=True)
        ),
    )


def council_view(state: CoreState, data: GameData) -> CouncilView:
    cb = data.balance.council
    state = ensure_council(state, data)  # a save brought forward by 0008
    council = state.sub(Council)
    terr = state.sub(Territory)
    members = state.sub(Members)
    player = player_person(state)
    leader = leader_id_of(council, player)
    appointable = tuple(
        Choice(h.plaza_id, plaza_name(data, h.plaza_id))
        for h in terr.holds
        if h.held and h.plaza_id != terr.home_plaza_id and council.holder_at(h.plaza_id) is None
    )
    eligible = tuple(
        Choice(pid, name_of(state, pid))
        for pid in members.active_ids(PLAYER_ORG_ID)
        if pid not in (player, leader)
        and council.holder(pid) is None
        and (p := members.person(pid)) is not None
        and rank_at_least(data, p.level, cb.holder_min_rank)
    )
    resolved = [m for m in council.motions if m.status != "open"]
    resolved.sort(key=lambda m: (-m.resolved_turn, -m.id))
    return CouncilView(
        standing=council.standing,
        leader_id=leader,
        leader_name=name_of(state, leader),
        rate_bp=council.rate_bp,
        rate_set_turn=council.rate_set_turn,
        min_rate_bp=cb.tribute.min_rate_bp,
        max_rate_bp=cb.tribute.max_rate_bp,
        step_bp=cb.tribute.step_bp,
        mandate=council.mandate,
        max_mandate=cb.expansion.max_mandate,
        claims_this_year=council.claims if council.claims_year == year_of(state) else 0,
        max_seats=cb.max_seats,
        seats_filled=len(council.seated()),
        mean_confidence=mean_confidence(council, state.turn, cb, player),
        months_low=council.months_low,
        low_months=cb.confidence.low_months,
        low_line=cb.confidence.low,
        purse_cents=council.purse_cents,
        sitdowns_left=max(0, cb.lobby.sitdowns_per_meeting - council.sitdowns_used),
        payment_cents=cb.lobby.payment_cents,
        agenda_month=cb.agenda_month,
        meeting_month=cb.meeting_month,
        members=tuple(_member(state, data, h) for h in council.holders),
        agenda=tuple(motion_view(state, data, m) for m in council.open_motions()),
        past=tuple(motion_view(state, data, m) for m in resolved[:PAST_MOTIONS]),
        challenges=tuple(
            ChallengeView(
                id=c.id,
                challenger_id=c.challenger_id,
                challenger_name=name_of(state, c.challenger_id),
                plaza_name=plaza_name(data, c.plaza_id),
                opened_turn=c.opened_turn,
                status=c.status,
                resolved_turn=c.resolved_turn,
                motion_id=c.motion_id,
            )
            for c in reversed(council.challenges)
        ),
        splinters=tuple(
            SplinterView(
                id=s.id,
                leader_name=name_of(state, s.leader_id),
                plaza_id=s.plaza_id,
                plaza_name=plaza_name(data, s.plaza_id),
                members=s.members,
                split_turn=s.split_turn,
            )
            for s in council.splinters
        ),
        appointable_plazas=appointable,
        eligible_holders=eligible,
        penalised_plaza_ids=tuple(sorted(penalised_plazas(state, data))),
        game_over=council.game_over,
    )


# --- Explain -------------------------------------------------------------------------------------


def _line(label: str, value: float, unit: ExplainUnit = "points") -> CouncilExplainLine:
    return CouncilExplainLine(label, value, unit)


def target_lines(h: PlazaHolder, heat_band: str = "") -> tuple[CouncilExplainLine, ...]:
    """The last step's target terms, in the order the target adds them (with the clamp to
    0-100 as its own line when it bites), so they sum to the target."""
    terms: tuple[CouncilExplainLine, ...] = (
        _line("Neutral", CONFIDENCE_NEUTRAL),
        _line(
            f"Earnings: share {h.share_12_cents / 100:,.0f} against "
            f"{h.expected_12_cents / 100:,.0f} expected over {h.months_counted} month(s)",
            h.t_earnings,
        ),
        _line(f"Tribute fairness at {h.rate_bp // 100}%", h.t_fairness),
        _line(f"Losses: {h.lost_12} member(s) lost in 12 months, {h.owed} owed pay", h.t_losses),
        _line(
            f"Relationship with the leader: {h.relationship_label}"  # PL-M10c
            if h.relationship_label
            else f"Relationship: loyalty {h.loyalty_lo}-{h.loyalty_hi}",
            h.t_relationship,
        ),
        _line("Appointment", h.t_appointed),
        _line(f"Organisation heat ({heat_band})" if heat_band else "Organisation heat", h.t_heat),
        _line("The leader's background", h.t_background),
    )
    raw = 0.0
    for t in terms:
        raw += t.value
    if raw != h.last_target:
        terms = (*terms, _line("Held within 0-100", h.last_target - raw))
    return (*terms, _line("Target", h.last_target))


def explain_confidence(state: CoreState, data: GameData, person_id: int) -> CouncilExplain:
    """A holder's confidence: last month's value, the step toward the target and any shocks
    since (they sum to the value shown); the target's terms are the notes."""
    council = state.sub(Council)
    h = council.holder(person_id)
    if h is None:
        raise PersonNotFoundError(f"{person_id} holds no plaza")
    if is_player_holder(council, h, player_person(state)):
        raise CouncilRuleError("you hold no confidence in the leader as a holder")
    drift = data.balance.council.confidence.drift_bp * 100 // BP
    lines: tuple[CouncilExplainLine, ...] = (
        _line("Confidence before the last council phase", h.last_before),
        _line(f"Step toward the target ({drift}% of the gap)", h.last_after - h.last_before),
        _line("Since then: lobbying and claims beyond the mandate", h.confidence - h.last_after),
    )
    if h.last_turn < 0:  # appointed since the last council phase
        lines = (_line("Confidence on appointment", h.confidence),)
    return CouncilExplain(
        f"{name_of(state, person_id)}'s confidence in the leader",
        "confidence",
        h.confidence,
        "points",
        "add",
        lines,
        target_lines(h, council_heat_band(state, data)) if h.last_turn >= 0 else (),  # PL-M5a
    )


def explain_tribute(state: CoreState, data: GameData, plaza_id: int) -> CouncilExplain:
    """A holder's last month: the plaza's posted tax, split into their share and tribute."""
    council = state.sub(Council)
    h = council.holder_at(plaza_id)
    if h is None:
        raise CouncilRuleError(f"{plaza_name(data, plaza_id)} has no holder")
    lines = (
        _line(f"{name_of(state, h.person_id)}'s share", h.share_cents, "cents"),
        _line(f"Tribute at {h.rate_bp // 100}%", h.tribute_cents, "cents"),
    )
    notes = (
        _line("The rule now", council.rate_bp, "bp"),
        _line("Expected share a month", expected_share_cents(data, plaza_id), "cents"),
    )
    return CouncilExplain(
        f"{plaza_name(data, plaza_id)}: plaza tax",
        "tribute",
        h.earnings_cents,
        "cents",
        "add",
        lines,
        notes,
    )


def explain_motion(state: CoreState, data: GameData, motion_id: int) -> CouncilExplain:
    """An open motion's prediction: each seat's weight, utility terms and yes chance, then the
    range and pass chance. The noise is unknown until the vote, so this is a range."""
    council = state.sub(Council)
    m = council.motion(motion_id)
    if m is None:
        raise MotionNotFoundError(f"no motion {motion_id}")
    if m.status != "open":
        raise CouncilRuleError("only an open motion has a prediction")
    pred = predict(state, data, motion_id)
    lines: list[CouncilExplainLine] = []
    for t, chance in zip(pred.terms, pred.chances_bp, strict=True):
        who = name_of(state, t.person_id)
        if t.fixed != -1:
            lines.append(_line(f"{who} (weight {t.weight}): decided", chance, "bp"))
            continue
        lines.append(
            _line(
                f"{who} (weight {t.weight}): support {t.support:+.2f}, proposal "
                f"{t.proposal:+.2f}, lobbying {t.lobby:+.2f}",
                chance,
                "bp",
            )
        )
    notes = (
        _line("Yes share, low (10th percentile)", pred.low_bp, "bp"),
        _line("Yes share, high (90th percentile)", pred.high_bp, "bp"),
        _line("Needed to pass", m.threshold_bp, "bp"),
        _line("Ballot noise sd", data.balance.council.vote.sd, "points"),
        *(  # PL-M15: already in the member's lobbying
            _line(f"Agreed with {name_of(state, t.person_id)} at a sit-down", support, "points")
            for t in pred.terms
            if (support := council_support(state, m.id, t.person_id))
        ),
    )
    return CouncilExplain(
        f"Motion {m.id}: {m.kind}", "motion", pred.pass_bp, "bp", "none", tuple(lines), notes
    )
