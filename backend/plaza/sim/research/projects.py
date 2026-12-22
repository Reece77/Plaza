"""Research projects (PL-M11; ADR PL-0014 sections 3 and 4): what may be started, who may work
it, and the month's payments, progress and completions, for the player and for rivals.

A project costs `cost / months` a paid month from dirty cash (`D5980_research`), the remainder
in the month it completes, so its payments sum to its cost. A month the organisation's dirty
cash does not cover makes no progress and is recorded unpaid (PL-0020 section 2). Progress a
paid month is the researcher's speed (10,000 with none); a node completes when progress reaches
`months x 10,000`, and is known from the next month. Nothing here draws.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.ledger import LedgerEntry, LedgerLine
from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.data_models import GameData
from plaza.sim.errors import ResearchRuleError
from plaza.sim.members import Members
from plaza.sim.precursors.timeline import open_to_all, timeline
from plaza.sim.research.config import Node
from plaza.sim.research.state import BP, Known, Project, Research
from plaza.sim.state import PLAYER_ORG_ID

RESEARCH_ACCOUNT: Final = "D5980_research"
RESEARCHER_STYLE: Final = "researcher"  # the work style that adds `research.style_bp`


def now_ym(state: CoreState) -> tuple[int, int]:
    return turn_to_ym(state.turn, state.meta.start_ym)


def known_now(
    state: CoreState, data: GameData, org_id: int, node: Node, rival: bool = False
) -> bool:
    """Whether the organisation knows the node this month: a founding node whose date has come,
    or a node whose project completed before this month. PL-M12: a family's date is its
    window's (`plaza.sim.precursors.timeline`), v1's for v1's families."""
    if node.founding is not None and node.founding.family is not None:
        if open_to_all(state, data, node.founding.family):
            return True
    elif node.kind == "founding" and (
        node.available_from is None or now_ym(state) >= node.available_from
    ):
        return True
    return any(
        k.node == node.key and k.turn < state.turn
        for k in state.sub(Research).known_of(org_id, rival)
    )


def family_open(state: CoreState, data: GameData, family: str) -> bool:
    """PL-M11: a process family is open to the player at its v1 date, or once researched early.
    With research untaken this is exactly v1's date check. PL-M12: a substitution family opens
    24 months after the control that prompts it lands."""
    if data.process_families.by_key(family) is None:
        return False
    if open_to_all(state, data, family):
        return True
    node = data.research.founding_family(family)
    return node is not None and known_now(state, data, PLAYER_ORG_ID, node)


@dataclass(frozen=True, slots=True)
class Startable:
    """Why a node can or cannot be started now (the screen's and the action's one check)."""

    ok: bool
    reason: str = ""


def can_start(
    state: CoreState, data: GameData, org_id: int, node: Node, rival: bool = False
) -> Startable:
    research = state.sub(Research)
    if not data.balance.research.enabled:
        return Startable(False, "research is switched off")
    if not node.researchable:
        return Startable(False, f"{node.name} is known from its date and cannot be researched")
    if known_now(state, data, org_id, node, rival) or research.knows(org_id, node.key, rival):
        return Startable(False, f"{node.name} is already known")
    ym = now_ym(state)
    if node.founding is not None and node.founding.family is not None:  # PL-M12
        family = node.founding.family
        if not timeline(state, data).announced(family, ym):
            return Startable(False, f"no control has prompted {node.name} yet")
    start = node.start_from()
    if start is not None and ym < start:
        return Startable(False, f"{node.name} cannot be started before {start[1]:02d}/{start[0]}")
    tree = data.research
    for req in node.requires:
        r = tree.by_key(req)
        if r is None or not known_now(state, data, org_id, r, rival):
            return Startable(False, f"{node.name} needs {r.name if r else req} first")
    if node.founding is not None and node.founding.family is not None:
        fam = data.process_families.by_key(node.founding.family)
        product = data.products.product(fam.product) if fam is not None else None
        if product is None or ym < product.unlock_ym:
            return Startable(False, f"{node.name}'s product is not on the market yet")
    active = research.active_in(org_id, node.branch, rival)
    if active is not None:
        name = tree.by_key(active.node)
        return Startable(False, f"{name.name if name else active.node} is running in this branch")
    return Startable(True)


def check_researcher(state: CoreState, person_id: int, node_key: str) -> None:
    """A researcher is an active member, not the leader, on no other active project."""
    from plaza.sim.structure import player_person  # not at import: state imports structure

    members = state.sub(Members)
    if person_id not in members.active_ids(PLAYER_ORG_ID):
        raise ResearchRuleError(f"person {person_id} is not an active member")
    if person_id == player_person(state):
        raise ResearchRuleError("the leader cannot be a researcher")
    for p in state.sub(Research).projects:
        if p.active and p.researcher_id == person_id and p.node != node_key:
            raise ResearchRuleError("that member is already researching")


def speed_bp(state: CoreState, data: GameData, project: Project) -> int:
    """A paid month's progress: 10,000, more with a skilled researcher, at most the cap."""
    rb = data.balance.research
    if project.researcher_id is None:
        return BP
    person = state.sub(Members).person(project.researcher_id)
    if person is None:
        return BP
    skill = person.skills[data.research.branch(project.branch).skill]
    bonus = int(rb.skill_step_bp * max(0.0, skill - rb.ref_skill))
    if person.work_style == RESEARCHER_STYLE:
        bonus += rb.style_bp
    return min(rb.max_speed_bp, BP + bonus)


def rival_speed_bp(data: GameData) -> int:
    return data.balance.research.rival_speed_bp


def target_bp(node: Node) -> int:
    return node.project_cost()[1] * BP


def due_cents(node: Node, project: Project, completes: bool) -> int:
    """This month's payment: the instalment, or what is left in the completing month."""
    cost, months = node.project_cost()
    left = cost - project.paid_cents
    return left if completes else min(cost // months, left)


def entry(turn: int, org_id: int, node: Node, amount: int) -> LedgerEntry:
    return LedgerEntry(
        turn,
        org_id,
        f"Research: {node.name}",
        (LedgerLine(RESEARCH_ACCOUNT, amount), LedgerLine(DIRTY_CASH, -amount)),
        book=DIRTY,
    )


def log_item(state: CoreState, kind: str, node: Node, org_id: int = PLAYER_ORG_ID) -> LogItem:
    params: tuple[tuple[str, int | str], ...] = (("branch", node.branch), ("node", node.name))
    return LogItem(
        turn=state.turn,
        entity_id=org_id,
        kind=kind,
        message=", ".join(f"{k}={v}" for k, v in params),
        template=kind,
        params=params,
        link_kind="research",
        link_id=node.id,
    )


@dataclass(frozen=True, slots=True)
class MonthOut:
    research: Research
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]
    unpaid: tuple[tuple[int, int], ...]  # (node id, cents) the player could not pay
    cash_left: int


def work_month(
    state: CoreState,
    data: GameData,
    research: Research,
    org_id: int,
    cash: int,
    *,
    rival: bool,
) -> MonthOut:
    """One organisation's active projects, in node-key order: pay, progress, complete."""
    entries: list[LedgerEntry] = []
    logs: list[LogItem] = []
    unpaid: list[tuple[int, int]] = []
    for project in research.projects_of(org_id, rival):
        if not project.active:
            continue
        node = data.research.by_key(project.node)
        if node is None:
            continue
        speed = rival_speed_bp(data) if rival else speed_bp(state, data, project)
        progress = project.progress_bp + speed
        completes = progress >= target_bp(node)
        due = due_cents(node, project, completes)
        if due > cash:
            unpaid.append((node.id, due))
            continue
        cash -= due
        if due > 0:
            entries.append(entry(state.turn, org_id, node, due))
        worked = replace(project, progress_bp=progress, paid_cents=project.paid_cents + due)
        if completes:
            research = research.without_project(org_id, node.key, rival)
            research = research.with_known(Known(org_id, node.key, state.turn), rival)
            if not rival:
                logs.append(log_item(state, "research_done", node))
        else:
            research = research.with_project(worked, rival)
    return MonthOut(research, tuple(entries), tuple(logs), tuple(unpaid), cash)


def tidy_researchers(state: CoreState) -> CoreState:
    """A researcher who left, or became the leader, leaves their project (it runs on at base
    speed). Nothing draws; with no researcher nothing changes."""
    from plaza.sim.structure import player_person

    research = state.sub(Research)
    if not research.researchers():
        return state
    active = set(state.sub(Members).active_ids(PLAYER_ORG_ID))
    leader = player_person(state)
    for p in research.projects:
        rid = p.researcher_id
        if rid is not None and (rid not in active or rid == leader):
            research = research.with_project(replace(p, researcher_id=None))
    return state.with_sub(research)
