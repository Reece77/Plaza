"""The player's research actions (PL-M11; ADR PL-0014 section 4; TST ADR-0014: immediate
actions). Each takes effect at once and moves no money: projects are paid in the month's
research phase. Each is refused, changing nothing, when a rule says no (`ResearchRuleError`).

- `start_research(node, researcher_id)`: start a project, or resume a stopped one with its
  progress, in a branch with nothing running.
- `stop_research(branch)`: stop the branch's project; its progress and payments are kept.
- `assign_researcher(branch, person_id)`: put a member on the branch's project, or take them
  off (None). While researching a member counts toward no site or route crew.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.errors import ResearchRuleError
from plaza.sim.research.config import BRANCH_KEYS
from plaza.sim.research.projects import can_start, check_researcher, log_item
from plaza.sim.research.state import Project, Research
from plaza.sim.state import PLAYER_ORG_ID


@dataclass(frozen=True, slots=True)
class StartResearch:
    node: str
    researcher_id: int | None = None
    kind: Literal["start_research"] = "start_research"


@dataclass(frozen=True, slots=True)
class StopResearch:
    branch: str
    kind: Literal["stop_research"] = "stop_research"


@dataclass(frozen=True, slots=True)
class AssignResearcher:
    branch: str
    person_id: int | None = None
    kind: Literal["assign_researcher"] = "assign_researcher"


type ResearchAction = StartResearch | StopResearch | AssignResearcher
RESEARCH_ACTION_TYPES: Final = (StartResearch, StopResearch, AssignResearcher)
RESEARCH_KINDS: Final = ("start_research", "stop_research", "assign_researcher")


def _branch(branch: str) -> str:
    if branch not in BRANCH_KEYS:
        raise ResearchRuleError(f"no research branch {branch!r}")
    return branch


def _running(state: CoreState, branch: str) -> Project:
    project = state.sub(Research).active_in(PLAYER_ORG_ID, _branch(branch))
    if project is None:
        raise ResearchRuleError(f"nothing is running in {branch}")
    return project


def apply_action(
    state: CoreState, action: ResearchAction, data: GameData
) -> tuple[CoreState, tuple[LogItem, ...]]:
    research = state.sub(Research)
    match action:
        case StartResearch():
            node = data.research.by_key(action.node)
            if node is None:
                raise ResearchRuleError(f"no research node {action.node!r}")
            ok = can_start(state, data, PLAYER_ORG_ID, node)
            if not ok.ok:
                raise ResearchRuleError(ok.reason)
            if action.researcher_id is not None:
                check_researcher(state, action.researcher_id, node.key)
            old = research.project(PLAYER_ORG_ID, node.key)
            project = (
                Project(PLAYER_ORG_ID, node.key, node.branch, state.turn)
                if old is None
                else replace(old, active=True)
            )
            project = replace(project, researcher_id=action.researcher_id)
            item = log_item(state, "research_started", node)
            return state.with_sub(research.with_project(project)), (item,)
        case StopResearch():
            project = _running(state, action.branch)
            node = data.research.by_key(project.node)
            stopped = replace(project, active=False, researcher_id=None)
            items = (log_item(state, "research_stopped", node),) if node else ()
            return state.with_sub(research.with_project(stopped)), items
        case AssignResearcher():
            project = _running(state, action.branch)
            if action.person_id is not None:
                check_researcher(state, action.person_id, project.node)
            moved = replace(project, researcher_id=action.person_id)
            return state.with_sub(research.with_project(moved)), ()
