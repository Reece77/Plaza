"""What the player sees of the precursor eras and the substitution race (PL-M12; SC-0008).

A node shows its era, the controls announced so far and its terms against their base; a family
shows the player's own state, the month it opens to everyone and who was first through. A
control not yet announced, a family no control has prompted and a rival's project or progress
never appear: only the first through is named, as World news names it. Names follow
`timeline.shown_name` (ADR PL-0008).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from simcore.kernel.calendar import format_turn, ym_to_turn
from simcore.kernel.hidden import view
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.precursors.config import StepKind
from plaza.sim.precursors.race import first_through, lead_months_left
from plaza.sim.precursors.timeline import EraNow, Month, named
from plaza.sim.research.projects import can_start, family_open
from plaza.sim.research.state import Known, Research
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID, Organisation

type Era = Literal["unlisted", "listed", "tightened"]
type RaceState = Literal["open", "researching", "can_start", "not_yet"]


@dataclass(frozen=True, slots=True)
class ControlView:
    """One announced control on a node."""

    title: str
    kind: StepKind
    announced_label: str
    lands_label: str
    in_force: bool
    generated: bool
    cost_bp: int  # what it adds, of the base cost (0 for one that is only shown)
    risk_bp: int
    tracking: int


@dataclass(frozen=True, slots=True)
class NodeEra:
    era: Era
    named: bool  # whether a public list has named it
    base_cost_cents: int
    base_risk_bp: int
    base_tracking: int
    controls: tuple[ControlView, ...]


@view(source=Known)
@dataclass(frozen=True, slots=True)
class FirstView:
    name: str
    you: bool
    date_label: str


@dataclass(frozen=True, slots=True)
class RaceRow:
    family: str
    name: str
    node: str | None  # its research node, for the link
    state: RaceState
    reason: str  # why it cannot be started, when it is not yet open
    opens_label: str
    first: FirstView | None
    lead_months: int  # months of the player's own lead left


@dataclass(frozen=True, slots=True)
class RaceView:
    product: str
    name: str
    rows: tuple[RaceRow, ...]


def month_label(ym: Month) -> str:
    return format_turn(ym_to_turn(ym[0], ym[1], ym), ym)  # the month itself, from any start


def era_of(now: EraNow, node: str) -> Era:
    kinds = {s.kind for s in now.line.steps_of(node) if s.lands <= now.ym}
    if "tightening" in kinds:
        return "tightened"
    return "listed" if named(now.data, now.line, node, now.ym) else "unlisted"


def node_era(now: EraNow, node: str) -> NodeEra:
    base = now.data.precursors.by_key(node)
    assert base is not None, node
    rows = []
    for step in now.line.steps_of(node):
        if step.announced > now.ym:
            continue
        add = now.data.balance.eras.step(step.kind)
        rows.append(
            ControlView(
                title=step.title,
                kind=step.kind,
                announced_label=month_label(step.announced),
                lands_label=month_label(step.lands),
                in_force=step.lands <= now.ym,
                generated=step.generated,
                cost_bp=0 if add is None else add.cost_bp,
                risk_bp=0 if add is None else add.risk_bp,
                tracking=0 if add is None else add.tracking,
            )
        )
    return NodeEra(
        era=era_of(now, node),
        named=named(now.data, now.line, node, now.ym),
        base_cost_cents=base.cost_cents,
        base_risk_bp=base.scheduling_risk_bp,
        base_tracking=base.tracking,
        controls=tuple(rows),
    )


def _first(state: CoreState, data: GameData, family: str) -> FirstView | None:
    """The first through, from the month after it completes (as World news reports it)."""
    first = first_through(state, data, family)
    if first is None or first.turn >= state.turn:
        return None
    you = first.org_id == PLAYER_ORG_ID
    rival = None if you else state.sub(Rivals).rival(first.org_id)
    name = state.sub(Organisation).name if you else ("" if rival is None else rival.name)
    return FirstView(name, you, format_turn(first.turn, state.meta.start_ym))


def race_view(state: CoreState, data: GameData, now: EraNow) -> tuple[RaceView, ...]:
    """Each product a control has reached: its families, oldest first."""
    research = state.sub(Research)
    out = []
    for product in sorted(data.products.products, key=lambda p: p.id):
        families = sorted(data.process_families.of_product(product.key), key=lambda f: f.id)
        prompted = [f for f in families if f.key in now.line.windows]
        if not any(now.line.announced(f.key, now.ym) for f in prompted):
            continue
        rows = []
        for f in families:
            if not now.line.announced(f.key, now.ym):
                continue
            window = now.line.windows.get(f.key)
            opens = f.available_from if window is None else window.opens
            assert opens is not None, f.key
            node = data.research.founding_family(f.key)
            state_now: RaceState = "not_yet"
            reason = ""
            if family_open(state, data, f.key):
                state_now = "open"
            elif node is not None:
                project = research.project(PLAYER_ORG_ID, node.key)
                ok = can_start(state, data, PLAYER_ORG_ID, node)
                if project is not None and project.active:
                    state_now = "researching"
                elif ok.ok:
                    state_now = "can_start"
                else:
                    reason = ok.reason
            rows.append(
                RaceRow(
                    family=f.key,
                    name=f.name,
                    node=None if node is None or window is None else node.key,
                    state=state_now,
                    reason=reason,
                    opens_label=month_label(opens),
                    first=_first(state, data, f.key),
                    lead_months=lead_months_left(state, data, PLAYER_ORG_ID, f.key),
                )
            )
        out.append(RaceView(product.key, product.name, tuple(rows)))
    return tuple(out)
