"""The council API (PL-M6 sub-task 12): seats and members with confidence and tribute, the rule
and mandate, months below the line and any challenge, the agenda with predicted ranges, past
meetings, splinters and the player's standing; Explain on a member's confidence, a holder's
tribute and an open motion; the council actions' request bodies, and the inbox lines the council
writes.

Responses are built only from `plaza.sim.council_views` (SC-0008): ambition and informant risk
appear in no response.
"""

from __future__ import annotations

from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel
from simcore.kernel.calendar import format_turn

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim import council_actions as acts
from plaza.sim.council_views import (
    CouncilExplain,
    MotionView,
    council_view,
    explain_confidence,
    explain_motion,
    explain_tribute,
)

# The inbox lines the council writes, in Plaza's words: outcomes only (ADR PL-0008 section 4).
TEMPLATES: Final[dict[str, str]] = {
    "holder_appointed": "{name} now holds {plaza} and sits on the council.",
    "holder_removed": "{name} no longer holds {plaza}.",
    "holder_lost_plaza": "{name} no longer holds {plaza}.",
    "motion_proposed": "The leader's proposal on the {motion} motion is {value}.",
    "lobby_payment": "{name} received a council payment.",
    "lobby_sitdown": "The leader sat down with {name}.",
    "council_agenda": "The council's agenda is open: the meeting is next month.",
    "council_tribute_passed": "The council passed the tribute rule ({yes} for, {no} against).",
    "council_tribute_failed": "The council rejected the tribute rule ({yes} for, {no} against).",
    "council_expansion_passed": "The council approved {proposal} new claim(s) for next year.",
    "council_expansion_failed": "The council approved no new claims for next year.",
    "council_remove_leader_passed": "The council voted to remove the leader ({yes} to {no}).",
    "council_remove_leader_failed": "The council kept the leader ({yes} to {no}).",
    "council_ballot": "{name} voted {vote} (weight {weight}).",
    "challenger_rises": "{name} of {plaza} has challenged the leader.",
    "challenge_lapsed": "The challenge to the leader lapsed.",
    "challenge_failed_player": "Your challenge failed: the leader stays.",
    "leader_survived": "The leader survived {name}'s challenge.",
    "leader_deposed": "The council deposed the leader: {name} now leads. You hold your home plaza.",
    "player_restored": "The council restored you as leader.",
    "crew_split": "{name}'s crew split away with {plaza} ({members} member(s)).",
    "claim_over_mandate": "A claim on {plaza} went beyond the council's mandate.",
    "successor_chosen": "{name} succeeds as leader.",
    "no_successor": "No successor could be found: the organisation has no leader.",
    "player_captured": (
        "You were convicted while a plaza holder: your part in the organisation is over."
    ),
}


class CouncilSeatOut(BaseModel):
    person_id: int
    name: str
    weight: int
    confidence: float
    paid: bool
    sitdown: bool
    fixed: int
    vote: int
    chance_bp: int


class MotionOut(BaseModel):
    id: int
    kind: Literal["tribute", "expansion", "remove_leader", "break_alliance"]  # PL-M7b
    opened_label: str
    proposal: int
    standing: int
    threshold_bp: int
    subject_id: int
    subject_name: str
    status: Literal["open", "passed", "failed"]
    yes_weight: int
    no_weight: int
    resolved_label: str | None
    low_bp: int
    high_bp: int
    pass_bp: int
    seats: list[CouncilSeatOut]


class CouncilMemberOut(BaseModel):
    person_id: int
    name: str
    plaza_id: int
    plaza_name: str
    since_label: str
    seated: bool
    is_player: bool
    weight: int
    confidence: float | None
    trend: float
    share_12_cents: int
    expected_12_cents: int
    months_counted: int
    earnings_cents: int
    share_cents: int
    tribute_cents: int


class ChallengeOut(BaseModel):
    id: int
    challenger_id: int
    challenger_name: str
    plaza_name: str
    opened_label: str
    status: Literal["open", "survived", "deposed", "split"]
    resolved_label: str | None
    motion_id: int


class SplinterOut(BaseModel):
    id: int
    leader_name: str
    plaza_id: int
    plaza_name: str
    members: int
    split_label: str


class ChoiceOut(BaseModel):
    id: int
    name: str


class CouncilOut(BaseModel):
    date_label: str
    standing: Literal["leader", "holder"]
    leader_id: int
    leader_name: str
    rate_bp: int
    rate_set_label: str | None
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
    members: list[CouncilMemberOut]
    agenda: list[MotionOut]
    past: list[MotionOut]
    challenges: list[ChallengeOut]
    splinters: list[SplinterOut]
    appointable_plazas: list[ChoiceOut]
    eligible_holders: list[ChoiceOut]
    penalised_plaza_ids: list[int]
    game_over: str


class CouncilExplainLineOut(BaseModel):
    label: str
    value: float
    unit: Literal["points", "cents", "bp", "weight", "count"]


class CouncilExplainOut(BaseModel):
    subject: str
    kind: Literal["confidence", "tribute", "motion"]
    total: float
    unit: Literal["points", "cents", "bp", "weight", "count"]
    how: Literal["add", "none"]
    lines: list[CouncilExplainLineOut]
    notes: list[CouncilExplainLineOut]


# --- action bodies -------------------------------------------------------------------------------


class AppointHolderIn(BaseModel):
    kind: Literal["appoint_holder"]
    plaza_id: int
    person_id: int


class RemoveHolderIn(BaseModel):
    kind: Literal["remove_holder"]
    plaza_id: int


class ProposeIn(BaseModel):
    kind: Literal["propose"]
    motion_id: int
    value: int


class LobbyIn(BaseModel):
    kind: Literal["lobby"]
    motion_id: int
    person_id: int
    method: Literal["payment", "sitdown"]


class CastVoteIn(BaseModel):
    kind: Literal["cast_vote"]
    motion_id: int
    yes: bool


COUNCIL_BODIES: Final = (AppointHolderIn, RemoveHolderIn, ProposeIn, LobbyIn, CastVoteIn)


def to_action(body: Any) -> acts.CouncilAction:
    fields = body.model_dump(exclude={"kind"})
    match body.kind:
        case "appoint_holder":
            return acts.AppointHolder(**fields)
        case "remove_holder":
            return acts.RemoveHolder(**fields)
        case "propose":
            return acts.Propose(**fields)
        case "lobby":
            return acts.Lobby(**fields)
        case _:
            return acts.CastVote(**fields)


# --- converters ----------------------------------------------------------------------------------


def _label(turn: int, start: tuple[int, int]) -> str | None:
    return None if turn < 0 else format_turn(turn, start)


def _motion(v: MotionView, start: tuple[int, int]) -> MotionOut:
    return MotionOut(
        id=v.id,
        kind=v.kind,
        opened_label=format_turn(v.opened_turn, start),
        proposal=v.proposal,
        standing=v.standing,
        threshold_bp=v.threshold_bp,
        subject_id=v.subject_id,
        subject_name=v.subject_name,
        status=v.status,
        yes_weight=v.yes_weight,
        no_weight=v.no_weight,
        resolved_label=_label(v.resolved_turn, start),
        low_bp=v.low_bp,
        high_bp=v.high_bp,
        pass_bp=v.pass_bp,
        seats=[
            CouncilSeatOut(
                person_id=s.person_id,
                name=s.name,
                weight=s.weight,
                confidence=s.confidence,
                paid=s.paid,
                sitdown=s.sitdown,
                fixed=s.fixed,
                vote=s.vote,
                chance_bp=s.chance_bp,
            )
            for s in v.seats
        ],
    )


def _explain(v: CouncilExplain) -> CouncilExplainOut:
    return CouncilExplainOut(
        subject=v.subject,
        kind=v.kind,
        total=v.total,
        unit=v.unit,
        how=v.how,
        lines=[CouncilExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.lines],
        notes=[CouncilExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.notes],
    )


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _ = saves.read_state(path)
        return state, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/council",
        response_model=CouncilOut,
        responses=errors,
        operation_id="getCouncil",
    )
    def get_council(slug: str) -> CouncilOut:
        """The council: members, the rule and mandate, the agenda with predicted ranges, past
        meetings, challenges, splinters and the player's standing."""
        state, data = _read(slug)
        start = state.meta.start_ym
        v = council_view(state, data)
        return CouncilOut(
            date_label=format_turn(state.turn, start),
            standing=v.standing,
            leader_id=v.leader_id,
            leader_name=v.leader_name,
            rate_bp=v.rate_bp,
            rate_set_label=_label(v.rate_set_turn, start),
            min_rate_bp=v.min_rate_bp,
            max_rate_bp=v.max_rate_bp,
            step_bp=v.step_bp,
            mandate=v.mandate,
            max_mandate=v.max_mandate,
            claims_this_year=v.claims_this_year,
            max_seats=v.max_seats,
            seats_filled=v.seats_filled,
            mean_confidence=v.mean_confidence,
            months_low=v.months_low,
            low_months=v.low_months,
            low_line=v.low_line,
            purse_cents=v.purse_cents,
            sitdowns_left=v.sitdowns_left,
            payment_cents=v.payment_cents,
            agenda_month=v.agenda_month,
            meeting_month=v.meeting_month,
            members=[
                CouncilMemberOut(
                    person_id=m.person_id,
                    name=m.name,
                    plaza_id=m.plaza_id,
                    plaza_name=m.plaza_name,
                    since_label=format_turn(m.since_turn, start),
                    seated=m.seated,
                    is_player=m.is_player,
                    weight=m.weight,
                    confidence=m.confidence,
                    trend=m.trend,
                    share_12_cents=m.share_12_cents,
                    expected_12_cents=m.expected_12_cents,
                    months_counted=m.months_counted,
                    earnings_cents=m.earnings_cents,
                    share_cents=m.share_cents,
                    tribute_cents=m.tribute_cents,
                )
                for m in v.members
            ],
            agenda=[_motion(m, start) for m in v.agenda],
            past=[_motion(m, start) for m in v.past],
            challenges=[
                ChallengeOut(
                    id=c.id,
                    challenger_id=c.challenger_id,
                    challenger_name=c.challenger_name,
                    plaza_name=c.plaza_name,
                    opened_label=format_turn(c.opened_turn, start),
                    status=c.status,
                    resolved_label=_label(c.resolved_turn, start),
                    motion_id=c.motion_id,
                )
                for c in v.challenges
            ],
            splinters=[
                SplinterOut(
                    id=s.id,
                    leader_name=s.leader_name,
                    plaza_id=s.plaza_id,
                    plaza_name=s.plaza_name,
                    members=s.members,
                    split_label=format_turn(s.split_turn, start),
                )
                for s in v.splinters
            ],
            appointable_plazas=[ChoiceOut(id=c.id, name=c.name) for c in v.appointable_plazas],
            eligible_holders=[ChoiceOut(id=c.id, name=c.name) for c in v.eligible_holders],
            penalised_plaza_ids=list(v.penalised_plaza_ids),
            game_over=v.game_over,
        )

    @router.get(
        "/api/saves/{slug}/council/explain/confidence/{person_id}",
        response_model=CouncilExplainOut,
        responses=errors,
        operation_id="explainConfidence",
    )
    def get_explain_confidence(slug: str, person_id: int) -> CouncilExplainOut:
        """A holder's confidence in the leader: last month's value, the step and shocks since
        (they sum to it), with the target's terms."""
        state, data = _read(slug)
        return _explain(explain_confidence(state, data, person_id))

    @router.get(
        "/api/saves/{slug}/council/explain/tribute/{plaza_id}",
        response_model=CouncilExplainOut,
        responses=errors,
        operation_id="explainTribute",
    )
    def get_explain_tribute(slug: str, plaza_id: int) -> CouncilExplainOut:
        """A holder's last month: the plaza's tax, their share and the tribute."""
        state, data = _read(slug)
        return _explain(explain_tribute(state, data, plaza_id))

    @router.get(
        "/api/saves/{slug}/council/motions/{motion_id}/explain",
        response_model=CouncilExplainOut,
        responses=errors,
        operation_id="explainMotion",
    )
    def get_explain_motion(slug: str, motion_id: int) -> CouncilExplainOut:
        """An open motion's prediction: each seat's weight, terms and yes chance."""
        state, data = _read(slug)
        return _explain(explain_motion(state, data, motion_id))

    return router
