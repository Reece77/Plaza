"""Suppliers and the eras (PL-M12; ADR PL-0022 section 4): who joins, who stops trading.

`joining` names the supply nodes a save has no suppliers for yet: a substitution family's
precursors, from the month the family can first be researched (and any earlier node a save from
an older version lacks, as PL-M7c). `land_controls` runs before the month's orders: each
trading supplier of a node a control lands on draws once on row 45, key `(0, supplier_id)`, and
may stop trading in it for good; a node always keeps one supplier (the lowest id, should all of
them draw to leave). A site that bought from one that left moves to the lowest-id trading
supplier its family accepts, and the report says so.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import replace
from typing import Final

import numpy as np
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.precursors.config import BP
from plaza.sim.precursors.timeline import EraNow, Month, Step, shown_name, timeline, ym_of
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply_state import PRECURSOR_SLOT, Supplier, Supply

GONE_TURN: Final = 1_000_000  # tunable-exempt: a supplier that left never trades again
SUPPLIER_KEY: Final = 0  # tunable-exempt: row 45's key for a supplier's drop
RIVAL_KEY: Final = 1  # tunable-exempt: row 45's key for a rival's start


def precursor_draw(rng: RngFactory, turn: int, what: int, entity_id: int) -> np.random.Generator:
    """Row 45 `precursor`, key (what, entity_id): the one call site."""
    return rng.stream(turn, "precursor", what, entity_id)


def has_left(supplier: Supplier) -> bool:
    return supplier.available_turn >= GONE_TURN


def joining(state: CoreState, data: GameData, have: Collection[str]) -> dict[str, Month | None]:
    """The nodes in trade this month with no suppliers in the save: each with the month its
    family could first be researched, or None for a node dated in `precursors.yaml`."""
    line, ym = timeline(state, data), ym_of(state)
    out: dict[str, Month | None] = {}
    for p in data.precursors.precursors:
        if p.key in have or not line.in_trade(p.key, ym):
            continue
        window = line.window_of.get(p.key)
        out[p.key] = None if window is None else window.research_from
    for c in data.reagent_categories.categories:
        if c.key not in have:
            out[c.key] = None
    return out


def _log(turn: int, template: str, link_kind: str, link_id: int, **params: int | str) -> LogItem:
    ordered = tuple(sorted(params.items()))
    return LogItem(
        turn=turn,
        entity_id=PLAYER_ORG_ID,
        kind=template,
        message=", ".join(f"{k}={v}" for k, v in ordered),
        template=template,
        params=ordered,
        link_kind=link_kind,
        link_id=link_id,
    )


def _drop_bp(data: GameData, steps: tuple[Step, ...]) -> int:
    """The chance a supplier leaves this month: the highest of the steps landing."""
    found = [t.drop_bp for s in steps if (t := data.balance.eras.step(s.kind)) is not None]
    return max(found, default=0)


def land_controls(
    state: CoreState, rng: RngFactory, data: GameData, now: EraNow
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """The month's landings (module docstring). Nothing lands: nothing changes or draws."""
    turn = state.turn
    logs: list[LogItem] = []
    supply = state.sub(Supply)
    left: set[int] = set()
    for p in sorted(data.precursors.precursors, key=lambda p: p.id):
        drop_bp = _drop_bp(data, now.landing(p.key))
        if drop_bp <= 0:
            continue
        trading = [s for s in supply.suppliers if s.node == p.key and s.available_turn <= turn]
        going = [
            s
            for s in trading
            if float(precursor_draw(rng, turn, SUPPLIER_KEY, s.id).random()) * BP < drop_bp
        ]
        if len(going) == len(trading):
            going = going[1:]
        name = shown_name(data, now.line, p.key, now.ym)
        logs.append(_log(turn, "control_landed", "precursor", p.id, node=name, left=len(going)))
        for s in going:
            left.add(s.id)
            supply = supply.put_supplier(replace(s, available_turn=GONE_TURN))
            logs.append(_log(turn, "supplier_left", "supplier", s.id, supplier=s.name, node=name))
    if not left:
        return state, tuple(logs)
    for site in supply.sites:
        if site.supplier_for(PRECURSOR_SLOT) not in left:
            continue
        family = data.process_families.by_key(site.family)
        accepts = () if family is None else family.accepts
        found = next(
            (s for s in supply.suppliers if s.node in accepts and s.available_turn <= turn), None
        )
        if found is None:
            continue
        chosen = dict(site.suppliers) | {PRECURSOR_SLOT: found.id}
        supply = supply.put_site(replace(site, suppliers=tuple(sorted(chosen.items()))))
        logs.append(
            _log(turn, "site_supplier_moved", "site", site.id, site=site.id, supplier=found.name)
        )
    return state.with_sub(supply), tuple(logs)
