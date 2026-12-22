"""The Research screen's views (PL-M11; ADR PL-0014 section 4; SC-0008).

Everything here is shown to the player: the tree with each node's status, a running project's
progress (in tenths) and months left as a range from its researcher's revealed skill (never the
true speed), payments made and to make, each known node's effect now, and Explain for a node.
Rivals' research never appears here: the Rival page shows a band per branch only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.kernel.hidden import view
from simcore.people.reveal import revealed_range
from simcore.state import CoreState

from plaza.sim.agency_state import AgencyState
from plaza.sim.data_models import GameData
from plaza.sim.errors import ResearchRuleError
from plaza.sim.member_views import full_name
from plaza.sim.members import Members
from plaza.sim.precursors.timeline import timeline, ym_of
from plaza.sim.research.config import Node
from plaza.sim.research.keys import LABELS
from plaza.sim.research.modifiers import decay_share_bp, factor_bp
from plaza.sim.research.projects import can_start, known_now, target_bp
from plaza.sim.research.state import BP, Project, Research
from plaza.sim.state import PLAYER_ORG_ID

type NodeStatus = Literal["known", "running", "stopped", "available", "locked"]
type Unit = Literal["bp", "cents", "months", "level", "count"]
TENTH: Final = 1000  # progress is shown in tenths of a node (bp)
CAPABILITY_LABELS: Final[dict[str, str]] = {
    "surveillance": "surveillance",
    "informant_programmes": "informant programmes",
    "financial_intelligence": "financial intelligence",
    "interdiction": "interdiction",
}


@dataclass(frozen=True, slots=True)
class EffectView:
    key: str
    label: str
    base_bp: int  # the node's modifier as researched
    now_bp: int  # after decay (equal to the base for a node that does not decay)


@dataclass(frozen=True, slots=True)
class NodeView:
    id: int
    key: str
    name: str
    branch: str
    kind: str  # founding or research
    tier: int
    summary: str
    cost_cents: int
    months: int
    requires: tuple[str, ...]  # names
    status: NodeStatus
    reason: str  # why it cannot start now ("" when it can, or is known or running)
    decays_against: str | None  # the capability a concealment node is rated against
    rated_level: int | None
    effects: tuple[EffectView, ...]


@view(source=Project)
@dataclass(frozen=True, slots=True)
class ProjectView:
    node: str
    name: str
    branch: str
    active: bool
    progress_tenths: int  # 0-9: tenths of the node done (never its exact progress)
    months_left_lo: int
    months_left_hi: int
    paid_cents: int
    to_pay_cents: int
    researcher_id: int | None
    researcher_name: str | None


@dataclass(frozen=True, slots=True)
class SkillRangeView:
    branch: str
    lo: int
    hi: int


@dataclass(frozen=True, slots=True)
class ResearcherOption:
    id: int
    name: str
    researching: str | None  # the branch they research now
    skills: tuple[SkillRangeView, ...]  # each branch's skill, as revealed


@dataclass(frozen=True, slots=True)
class BranchView:
    key: str
    label: str
    skill: str
    running: str | None  # the node running in it
    nodes: tuple[NodeView, ...]


@view(source=Research)
@dataclass(frozen=True, slots=True)
class ResearchView:
    enabled: bool
    branches: tuple[BranchView, ...]
    projects: tuple[ProjectView, ...]
    members: tuple[ResearcherOption, ...]
    spent_cents: int  # paid toward every project, finished or not


@dataclass(frozen=True, slots=True)
class ResearchExplainLine:
    label: str
    value: int
    unit: Unit


@dataclass(frozen=True, slots=True)
class ResearchExplain:
    node: str
    title: str
    lines: tuple[ResearchExplainLine, ...]
    notes: tuple[ResearchExplainLine, ...]


def _status(state: CoreState, data: GameData, node: Node) -> tuple[NodeStatus, str]:
    research = state.sub(Research)
    if known_now(state, data, PLAYER_ORG_ID, node) or research.knows(PLAYER_ORG_ID, node.key):
        return "known", ""
    project = research.project(PLAYER_ORG_ID, node.key)
    if project is not None and project.active:
        return "running", ""
    ok = can_start(state, data, PLAYER_ORG_ID, node)
    if project is not None:
        return "stopped", ok.reason
    return ("available", "") if ok.ok else ("locked", ok.reason)


def _effects(state: CoreState, data: GameData, node: Node) -> tuple[EffectView, ...]:
    share = decay_share_bp(state, data, node)
    return tuple(
        EffectView(m.key, LABELS[m.key], m.bp, _toward_zero(m.bp * share)) for m in node.modifiers
    )


def prompted(state: CoreState, data: GameData, node: Node) -> bool:
    """PL-M12: a substitution family is shown once a control has prompted it."""
    if node.founding is None or node.founding.family is None:
        return True
    return timeline(state, data).announced(node.founding.family, ym_of(state))


def _toward_zero(num: int) -> int:
    q = abs(num) // BP
    return q if num >= 0 else -q


def node_view(state: CoreState, data: GameData, node: Node) -> NodeView:
    status, reason = _status(state, data, node)
    cost, months = node.project_cost() if node.researchable else (0, 0)
    tree = data.research
    return NodeView(
        id=node.id,
        key=node.key,
        name=node.name,
        branch=node.branch,
        kind=node.kind,
        tier=node.tier,
        summary=node.summary,
        cost_cents=cost,
        months=months,
        requires=tuple((r.name if (r := tree.by_key(k)) else k) for k in node.requires),
        status=status,
        reason=reason,
        decays_against=None if node.decay is None else CAPABILITY_LABELS[node.decay.capability],
        rated_level=None if node.decay is None else node.decay.rated_level,
        effects=_effects(state, data, node),
    )


def _skill_range(state: CoreState, person_id: int, skill: str) -> tuple[int, int]:
    members = state.sub(Members)
    person = members.person(person_id)
    reveal = members.reveal(PLAYER_ORG_ID, person_id)
    if person is None or reveal is None:
        return 1, 20  # tunable-exempt: nothing revealed reads the whole 1-20 scale
    return revealed_range(person, reveal, skill)


def _months_left(state: CoreState, data: GameData, project: Project, node: Node) -> tuple[int, int]:
    """A range from the researcher's revealed skill: the slowest and fastest they might be."""
    rb = data.balance.research
    left = max(0, target_bp(node) - project.progress_bp)
    if project.researcher_id is None:
        n = -(-left // BP)
        return n, n
    lo, hi = _skill_range(state, project.researcher_id, data.research.branch(node.branch).skill)
    slow = min(rb.max_speed_bp, BP + int(rb.skill_step_bp * max(0.0, lo - rb.ref_skill)))
    fast = min(
        rb.max_speed_bp, BP + int(rb.skill_step_bp * max(0.0, hi - rb.ref_skill)) + rb.style_bp
    )
    return -(-left // fast), -(-left // slow)


def project_view(state: CoreState, data: GameData, project: Project) -> ProjectView | None:
    node = data.research.by_key(project.node)
    if node is None:
        return None
    cost, _months = node.project_cost()
    lo, hi = _months_left(state, data, project, node)
    person = (
        None if project.researcher_id is None else state.sub(Members).person(project.researcher_id)
    )
    return ProjectView(
        node=node.key,
        name=node.name,
        branch=node.branch,
        active=project.active,
        progress_tenths=min(9, project.progress_bp * 10 // max(1, target_bp(node))),
        months_left_lo=lo,
        months_left_hi=hi,
        paid_cents=project.paid_cents,
        to_pay_cents=cost - project.paid_cents,
        researcher_id=project.researcher_id,
        researcher_name=None if person is None else full_name(person),
    )


def research_view(state: CoreState, data: GameData, spent_cents: int = 0) -> ResearchView:
    """The Research screen. `spent_cents`: the research account's balance (the ledger's)."""
    from plaza.sim.structure import player_person  # not at import: state imports structure

    research = state.sub(Research)
    tree = data.research
    branches = tuple(
        BranchView(
            key=b.key,
            label=b.label,
            skill=b.skill,
            running=None if (p := research.active_in(PLAYER_ORG_ID, b.key)) is None else p.node,
            nodes=tuple(
                node_view(state, data, n) for n in tree.of_branch(b.key) if prompted(state, data, n)
            ),
        )
        for b in tree.branches
    )
    projects = tuple(
        v for p in research.projects if (v := project_view(state, data, p)) is not None
    )
    leader = player_person(state)
    members = state.sub(Members)
    working = {p.researcher_id: p.branch for p in research.projects if p.active}
    options = []
    for pid in members.active_ids(PLAYER_ORG_ID):
        person = members.person(pid)
        if pid == leader or person is None:
            continue
        skills = tuple(
            SkillRangeView(b.key, *_skill_range(state, pid, b.skill)) for b in tree.branches
        )
        options.append(ResearcherOption(pid, full_name(person), working.get(pid), skills))
    return ResearchView(
        enabled=data.balance.research.enabled,
        branches=branches,
        projects=projects,
        members=tuple(options),
        spent_cents=spent_cents,
    )


def explain_node(state: CoreState, data: GameData, key: str) -> ResearchExplain:
    """A node's effect: each modifier's base, the decay (the agency's level against the
    rating, both levels), what it adds now, the key's cap and the organisation's total."""
    node = data.research.by_key(key)
    if node is None or not prompted(state, data, node):
        raise ResearchRuleError(f"no research node {key!r}")
    lines: list[ResearchExplainLine] = []
    notes: list[ResearchExplainLine] = []
    share = decay_share_bp(state, data, node)
    if node.decay is not None:
        level = state.sub(AgencyState).level(node.decay.capability)
        what = CAPABILITY_LABELS[node.decay.capability]
        notes += [
            ResearchExplainLine(f"The agency's {what} level", level, "level"),
            ResearchExplainLine("Rated against level", node.decay.rated_level, "level"),
            ResearchExplainLine(
                "Lost per level above the rating", data.balance.research.decay_bp, "bp"
            ),
            ResearchExplainLine("Share of the effect kept", share, "bp"),
        ]
    for m in node.modifiers:
        label = LABELS[m.key]
        lines.append(ResearchExplainLine(f"{label}: as researched", m.bp, "bp"))
        if node.decay is not None:
            lines.append(ResearchExplainLine(f"{label}: now", _toward_zero(m.bp * share), "bp"))
        notes.append(
            ResearchExplainLine(f"{label}: cap", data.balance.research.caps_bp[m.key], "bp")
        )
        notes.append(
            ResearchExplainLine(
                f"{label}: your research in all",
                factor_bp(state, data, PLAYER_ORG_ID, m.key) - BP,
                "bp",
            )
        )
    if node.researchable:
        cost, months = node.project_cost()
        notes += [
            ResearchExplainLine("Cost", cost, "cents"),
            ResearchExplainLine("Months at base speed", months, "months"),
        ]
    return ResearchExplain(node.key, node.name, tuple(lines), tuple(notes))
