"""Rivals research (PL-M11; ADR PL-0014 section 6).

A rival with no project picks one each December: one uniform on stream `rival_research`
(row 43, key `(rival_id,)` at the December turn) falls among the branches its personality
weighs (`research_bp`), concealment's weight raised by its heat. Within the branch it takes
the cheapest node it may start that has a `rival_key`. It starts only when its dirty cash
covers `rival_cash_months` of its monthly costs. It pays and progresses as the player does
(`projects.work_month`), at `rival_speed_bp`. Its nodes reach four of its aggregates
through `rival_factor_bp`.
"""

from __future__ import annotations

from typing import Final

from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.research.config import BRANCH_KEYS, Node
from plaza.sim.research.modifiers import contributions
from plaza.sim.research.projects import can_start
from plaza.sim.research.state import BP, Project, Research
from plaza.sim.rivals_state import Rival

RIVAL_RESEARCH_STREAM: Final = (
    "rival_research"  # row 43, key (rival_id,), drawn at the December turn
)
CONCEALMENT: Final = "concealment"


def rival_factor_bp(state: CoreState, data: GameData, rival_id: int, rival_key: str) -> int:
    """10,000 + the bounded sum of the rival's known nodes' modifiers that reach `rival_key`
    (a node reaches the rival key it names, through its own modifiers' keys)."""
    research = state.sub(Research)
    if not research.known_of(rival_id, rival=True):
        return BP
    total, cap = 0, 0
    reaching = {m.key for n in data.research.nodes if n.rival_key == rival_key for m in n.modifiers}
    for key in sorted(reaching):
        parts = contributions(state, data, rival_id, key, rival=True)
        total += sum(c.bp for c in parts)
        if parts:
            cap = max(cap, data.balance.research.caps_bp[key])
    if cap == 0:
        return BP
    return BP + max(-cap, min(cap, total))


def candidates(state: CoreState, data: GameData, rival_id: int, branch: str) -> list[Node]:
    out = [
        n
        for n in data.research.of_branch(branch)
        if n.rival_key is not None and can_start(state, data, rival_id, n, rival=True).ok
    ]
    return sorted(out, key=lambda n: (n.project_cost()[0], n.id))


def choose(
    state: CoreState, rng: RngFactory, data: GameData, rival: Rival, cash: int, costs: int
) -> Node | None:
    """The rival's December choice, or None (busy, short of cash, or nothing to start)."""
    rb = data.balance.research
    if any(p.active for p in state.sub(Research).projects_of(rival.id, rival=True)):
        return None
    if cash < rb.rival_cash_months * max(costs, 1):
        return None
    weights = data.rivals.personality(rival.personality).research_bp
    options: list[tuple[int, Node]] = []
    for branch in BRANCH_KEYS:
        w = weights.get(branch, 0)
        if w <= 0:
            continue
        if branch == CONCEALMENT:
            w = w * (BP + rival.heat_bp * rb.rival_need_heat_bp // BP) // BP
        found = candidates(state, data, rival.id, branch)
        if found:
            options.append((w, found[0]))
    total = sum(w for w, _ in options)
    if total <= 0:
        return None
    gen = rng.stream(state.turn, "rival_research", rival.id)  # row 43, at December's turn
    u = float(gen.random())
    point = u * total
    for w, node in options:
        if point < w:
            return node
        point -= w
    return options[-1][1]


def start(research: Research, rival_id: int, node: Node, turn: int) -> Research:
    return research.with_project(Project(rival_id, node.key, node.branch, turn), rival=True)
