"""The substitution race (PL-M12; ADR PL-0022 sections 5 and 6).

**The lead.** The first live organisation to complete a substitution family before it opens to
everyone makes `eras.lead_output_bp` more of that product while it works in that family, for
`eras.lead_months` from the month after it completes, or until the family opens to everyone.
It is computed from the completion turns PL-M11 stores; nothing of its own is kept.

**Rivals.** A rival works in the newest family open to it. Its output and supply cost in that
product carry the family's squeeze: the same terms the player's sites pay (`timeline.terms`),
through the least squeezed precursor the family accepts. Each month a rival that makes the
product, runs no project and holds a substitution's whole cost in cash starts the newest one it
may with `eras.rival_start_bp`, one uniform on row 45, key `(1, rival_id)`.

With no control landed and no family researched every factor is 10,000 and nothing draws.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.precursors.config import BP
from plaza.sim.precursors.month import RIVAL_KEY, precursor_draw
from plaza.sim.precursors.timeline import EraNow, open_to_all, timeline, ym_of
from plaza.sim.research.config import Node
from plaza.sim.research.projects import can_start, known_now
from plaza.sim.research.state import Known, Research
from plaza.sim.rivals_state import Rival
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply_data import ProcessFamily

NO_CHANGE: Final = (BP, BP)


def first_through(state: CoreState, data: GameData, family: str) -> Known | None:
    """The first live organisation to complete the substitution family (the lower id when two
    complete in one month), or None. A rival that collapsed is no longer first."""
    if family not in timeline(state, data).windows:
        return None
    node = data.research.founding_family(family)
    if node is None:
        return None
    research = state.sub(Research)
    rows = [k for k in (*research.known, *research.rival_known) if k.node == node.key]
    return min(rows, key=lambda k: (k.turn, k.org_id), default=None)


def lead_months_left(state: CoreState, data: GameData, org_id: int, family: str) -> int:
    """The months of the lead still to run for the organisation in the family (0: none): at
    most `lead_months`, counted from the month after it completed. The family opening to all
    ends it sooner (`lead_bp`)."""
    first = first_through(state, data, family)
    if first is None or first.org_id != org_id or first.turn >= state.turn:
        return 0
    if open_to_all(state, data, family):
        return 0
    return max(0, first.turn + data.balance.eras.lead_months - state.turn + 1)


def lead_bp(state: CoreState, data: GameData, org_id: int, family: str) -> int:
    """The lead's factor on the organisation's output in the family (10,000: none)."""
    if lead_months_left(state, data, org_id, family) == 0:
        return BP
    return BP + data.balance.eras.lead_output_bp


# --- a family's squeeze -----------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Squeeze:
    """What controls have done to a family, against its constants (10,000: nothing)."""

    delivery_bp: int  # of the deliveries it could count on
    cost_bp: int  # of what one unit of every input cost


def squeeze(data: GameData, now: EraNow, family: ProcessFamily) -> Squeeze:
    """The family's least squeezed precursor's terms now against its constants."""
    product = data.products.product(family.product)
    rest = 0
    for key in () if product is None else product.requires:
        category = data.reagent_categories.by_key(key)
        rest += 0 if category is None else category.cost_cents
    weight = data.balance.supply.scheduling_weight_bp
    found: list[Squeeze] = []
    for key in family.accepts:
        base, terms = data.precursors.by_key(key), now.terms(key)
        assert base is not None, key
        before = BP - base.scheduling_risk_bp * weight // BP
        after = BP - terms.risk_bp * weight // BP
        found.append(
            Squeeze(
                delivery_bp=BP if before <= 0 else after * BP // before,
                cost_bp=(terms.cost_cents + rest) * BP // (base.cost_cents + rest),
            )
        )
    return max(found, key=lambda s: (s.delivery_bp, -s.cost_bp), default=Squeeze(BP, BP))


def rival_family(
    state: CoreState, data: GameData, rival_id: int, product: str
) -> ProcessFamily | None:
    """The newest family open to the rival for the product (its own research, or the date)."""
    out: ProcessFamily | None = None
    for family in sorted(data.process_families.of_product(product), key=lambda f: f.id):
        node = data.research.founding_family(family.key)
        if node is not None and known_now(state, data, rival_id, node, rival=True):
            out = family
    return out


def rival_terms(
    state: CoreState, data: GameData, now: EraNow, rival_id: int, product: str
) -> tuple[int, int]:
    """(output factor, supply cost factor) of the rival's month in the product, in bp."""
    line = now.line
    if not any(
        w.product == product and line.announced(w.family, now.ym) for w in line.windows.values()
    ):
        return NO_CHANGE  # a product no control has reached
    family = rival_family(state, data, rival_id, product)
    if family is None:
        return NO_CHANGE
    pressed = squeeze(data, now, family)
    lead = lead_bp(state, data, rival_id, family.key)
    return pressed.delivery_bp * lead // BP, pressed.cost_bp


# --- rivals start -----------------------------------------------------------------------------


def substitutions(state: CoreState, data: GameData, org_id: int, rival: bool) -> list[Node]:
    """The substitution families the organisation may start now, newest prompted first."""
    line = timeline(state, data)
    out: list[tuple[tuple[int, int], int, Node]] = []
    for key, window in line.windows.items():
        node = data.research.founding_family(key)
        if node is None or window.research_from is None:
            continue
        if can_start(state, data, org_id, node, rival).ok:
            out.append((window.research_from, node.id, node))
    return [n for _, _, n in sorted(out, key=lambda x: (x[0], x[1]), reverse=True)]


def rival_start(
    state: CoreState, rng: RngFactory, data: GameData, rival: Rival, cash: int
) -> Node | None:
    """The substitution the rival starts this month, or None (module docstring)."""
    if not timeline(state, data).any_announced(ym_of(state)):
        return None
    if any(p.active for p in state.sub(Research).projects_of(rival.id, rival=True)):
        return None
    for node in substitutions(state, data, rival.id, rival=True):
        assert node.founding is not None and node.founding.family is not None
        family = data.process_families.by_key(node.founding.family)
        if family is None or rival.capacity_of(family.product) <= 0:
            continue
        if cash < node.project_cost()[0]:
            continue
        u = float(precursor_draw(rng, state.turn, RIVAL_KEY, rival.id).random())
        return node if u * BP < data.balance.eras.rival_start_bp else None
    return None


def first_item(turn: int, family: ProcessFamily) -> LogItem:
    """The report line for the player's organisation coming first through."""
    return LogItem(
        turn=turn,
        entity_id=PLAYER_ORG_ID,
        kind="first_through",
        message=f"family={family.name}",
        template="first_through",
        params=(("family", family.name),),
        link_kind="research",
        link_id=family.id,
    )


def newly_first(state: CoreState, data: GameData) -> list[tuple[int, ProcessFamily]]:
    """(organisation, family) for each substitution first completed this month, before it
    opened to everyone: World news, and the player's own report line."""
    out: list[tuple[int, ProcessFamily]] = []
    for key in timeline(state, data).windows:
        first = first_through(state, data, key)
        family = data.process_families.by_key(key)
        if first is None or family is None or first.turn != state.turn:
            continue
        if not open_to_all(state, data, key):
            out.append((first.org_id, family))
    return out
