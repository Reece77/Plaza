"""The research API (PL-M11 sub-task 8; ADR PL-0014): the Research screen, Explain for a node,
the research actions' bodies for `POST /actions`, and the inbox lines research writes.

Responses are built only from `plaza.sim.research.views` (SC-0008): a project's progress in
tenths and its months left as a range from the researcher's revealed skill; rivals' research
never appears here.
"""

from __future__ import annotations

from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel
from simcore.kernel.ledger import account_balance

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim.research import actions as acts
from plaza.sim.research.projects import RESEARCH_ACCOUNT
from plaza.sim.research.views import ResearchExplain, explain_node, research_view
from plaza.sim.state import PLAYER_ORG_ID

# The inbox lines research writes, in Plaza's words.
TEMPLATES: Final[dict[str, str]] = {
    "research_started": "Research started in {branch}: {node}.",
    "research_stopped": "Research stopped in {branch}: {node}. Its progress is kept.",
    "research_done": "Research complete in {branch}: {node}. It counts from next month.",
}

type Unit = Literal["bp", "cents", "months", "level", "count"]


class EffectOut(BaseModel):
    key: str
    label: str
    base_bp: int
    now_bp: int


class NodeOut(BaseModel):
    id: int
    key: str
    name: str
    branch: str
    kind: Literal["founding", "research"]
    tier: int
    summary: str
    cost_cents: int
    months: int
    requires: list[str]
    status: Literal["known", "running", "stopped", "available", "locked"]
    reason: str
    decays_against: str | None
    rated_level: int | None
    effects: list[EffectOut]


class BranchOut(BaseModel):
    key: str
    label: str
    skill: str
    running: str | None
    nodes: list[NodeOut]


class ProjectOut(BaseModel):
    node: str
    name: str
    branch: str
    active: bool
    progress_tenths: int
    months_left_lo: int
    months_left_hi: int
    paid_cents: int
    to_pay_cents: int
    researcher_id: int | None
    researcher_name: str | None


class SkillRangeOut(BaseModel):
    branch: str
    lo: int
    hi: int


class ResearcherOptionOut(BaseModel):
    id: int
    name: str
    researching: str | None
    skills: list[SkillRangeOut]


class ResearchOut(BaseModel):
    enabled: bool
    branches: list[BranchOut]
    projects: list[ProjectOut]
    members: list[ResearcherOptionOut]
    spent_cents: int


class ResearchExplainLineOut(BaseModel):
    label: str
    value: int
    unit: Unit


class ResearchExplainOut(BaseModel):
    node: str
    title: str
    lines: list[ResearchExplainLineOut]
    notes: list[ResearchExplainLineOut]


# --- actions (one body per kind) -----------------------------------------------------------


class StartResearchIn(BaseModel):
    kind: Literal["start_research"]
    node: str
    researcher_id: int | None = None


class StopResearchIn(BaseModel):
    kind: Literal["stop_research"]
    branch: str


class AssignResearcherIn(BaseModel):
    kind: Literal["assign_researcher"]
    branch: str
    person_id: int | None = None


NODE_FIELDS: Final = tuple(f for f in NodeOut.model_fields if f not in ("requires", "effects"))
RESEARCH_BODIES: Final = (StartResearchIn, StopResearchIn, AssignResearcherIn)
_ACTIONS: Final[dict[str, type[acts.ResearchAction]]] = {
    "start_research": acts.StartResearch,
    "stop_research": acts.StopResearch,
    "assign_researcher": acts.AssignResearcher,
}


def to_action(body: Any) -> acts.ResearchAction:
    return _ACTIONS[body.kind](**body.model_dump(exclude={"kind"}))


def _explain(v: ResearchExplain) -> ResearchExplainOut:
    return ResearchExplainOut(
        node=v.node,
        title=v.title,
        lines=[ResearchExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.lines],
        notes=[ResearchExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.notes],
    )


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    @router.get(
        "/api/saves/{slug}/research",
        response_model=ResearchOut,
        responses=errors,
        operation_id="getResearch",
    )
    def get_research(slug: str) -> ResearchOut:
        """The Research screen: six branches of nodes, running projects and researchers."""
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, balances = saves.read_state(path)
        spent = account_balance(balances, PLAYER_ORG_ID, RESEARCH_ACCOUNT)
        v = research_view(state, loader.data_for(state), spent)
        return ResearchOut.model_validate(
            {
                "enabled": v.enabled,
                "branches": [
                    {
                        "key": b.key,
                        "label": b.label,
                        "skill": b.skill,
                        "running": b.running,
                        "nodes": [
                            {
                                **{
                                    f: getattr(n, f) for f in NodeOut.model_fields if f != "effects"
                                },
                                "requires": list(n.requires),
                                "effects": [vars_of(e) for e in n.effects],
                            }
                            for n in b.nodes
                        ],
                    }
                    for b in v.branches
                ],
                "projects": [vars_of(p) for p in v.projects],
                "members": [
                    {
                        "id": m.id,
                        "name": m.name,
                        "researching": m.researching,
                        "skills": [vars_of(s) for s in m.skills],
                    }
                    for m in v.members
                ],
                "spent_cents": v.spent_cents,
            }
        )

    @router.get(
        "/api/saves/{slug}/research/{node}/explain",
        response_model=ResearchExplainOut,
        responses=errors,
        operation_id="explainResearchNode",
    )
    def explain_research(slug: str, node: str) -> ResearchExplainOut:
        """Explain a node: its effect as researched and now, decay, caps and cost."""
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _ = saves.read_state(path)
        return _explain(explain_node(state, loader.data_for(state), node))

    return router


def vars_of(obj: Any) -> dict[str, Any]:
    """A slotted view's fields as a dict (for the response models)."""
    return {f: getattr(obj, f) for f in obj.__slots__}
