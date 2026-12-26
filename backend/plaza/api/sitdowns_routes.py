"""The sit-downs API (PL-M15 sub-task 8; ADR PL-0023): the open sit-down, who the leader can sit
down with, the agreements that run and past results, the bodies for `POST /actions`, and the
inbox's lines.

Responses are built only from `plaza.sim.sitdowns.views` (SC-0008): the counterpart's bar,
patience and chances stay in the engine. Every line reports a result (ADR PL-0008).
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim.sitdowns import actions as acts
from plaza.sim.sitdowns.views import ABOUT_LABELS, sitdowns_view, step_text

type About = Literal["truce", "supplier", "producer", "toll", "council"]
type End = Literal["agreed", "closed", "walked"]

TEMPLATES: Final[dict[str, str]] = {
    "sitdown_opened": "The leader sat down with {name}.",
    "sitdown_agreed": "Agreed with {name}: {terms}.",
    "sitdown_closed": "The sit-down with {name} ended with nothing agreed.",
    "sitdown_walked": "{name} left the table. Nothing is agreed.",
    "sitdown_term_ended": "The agreement with {name} has ended: {about}.",
}


def _lower(text: str) -> str:
    return text[:1].lower() + text[1:]


def render_params(template: str | None, params: dict[str, Any]) -> dict[str, Any]:
    """The lines' terms in the screen's words."""
    if template == "sitdown_agreed":
        terms = step_text(str(params["about"]), int(params["value"]))
        return {**params, "terms": _lower(terms)}
    if template == "sitdown_term_ended":
        return {**params, "about": _lower(ABOUT_LABELS[str(params["about"])])}
    return params


class SitdownStepOut(BaseModel):
    index: int
    label: str
    standing: bool
    can_ask: bool


class SitdownMoveOut(BaseModel):
    key: str
    label: str
    available: bool


class SitdownFactOut(BaseModel):
    index: int
    text: str
    named: bool


class SitdownRoundOut(BaseModel):
    topic: str
    moves: list[str]
    asked: str
    answer: str


class SitdownOut(BaseModel):
    id: int
    about: About
    about_label: str
    name: str
    subject: str
    round_no: int
    rounds_in_all: int
    topic: str
    moves_a_round: int
    moves: list[SitdownMoveOut]
    facts: list[SitdownFactOut]
    steps: list[SitdownStepOut]
    mood: str
    rounds: list[SitdownRoundOut]


class CounterpartOut(BaseModel):
    about: About
    about_label: str
    subject_id: int
    member_id: int
    name: str
    subject: str
    energy: int
    open: bool
    why_not: str


class SitdownTermOut(BaseModel):
    about: About
    about_label: str
    name: str
    subject: str
    text: str
    from_label: str
    until_label: str


class SitdownResultOut(BaseModel):
    id: int
    about: About
    about_label: str
    name: str
    date_label: str
    rounds: int
    end: End
    text: str


class SitdownsOut(BaseModel):
    current: SitdownOut | None
    counterparts: list[CounterpartOut]
    terms: list[SitdownTermOut]
    results: list[SitdownResultOut]
    energy_left: int
    wait_months: int
    walkout_wait_months: int


class OpenSitdownIn(BaseModel):
    kind: Literal["open_sitdown"]
    about: About
    subject_id: int
    member_id: int = 0


class SitdownRoundIn(BaseModel):
    kind: Literal["sitdown_round"]
    moves: list[str] = Field(default=[], max_length=10)
    fact: int | None = None
    ask: int | None = Field(default=None, ge=0)


class CloseSitdownIn(BaseModel):
    kind: Literal["close_sitdown"]


SITDOWN_BODIES: Final = (OpenSitdownIn, SitdownRoundIn, CloseSitdownIn)


def to_action(body: Any) -> acts.SitdownAction:
    match body:
        case OpenSitdownIn():
            return acts.OpenSitdown(body.about, body.subject_id, body.member_id)
        case SitdownRoundIn():
            return acts.SitdownRound(tuple(body.moves), body.fact, body.ask)
        case _:
            return acts.CloseSitdown()


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    @router.get(
        "/api/saves/{slug}/sitdowns",
        response_model=SitdownsOut,
        responses=errors,
        operation_id="getSitdowns",
    )
    def get_sitdowns(slug: str) -> SitdownsOut:
        """The open sit-down, who the leader can sit down with and why not, the agreements that
        run, and past results, newest first."""
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _balances = saves.read_state(path)
        return SitdownsOut(**asdict(sitdowns_view(state, loader.data_for(state))))

    return router
