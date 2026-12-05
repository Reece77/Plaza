"""The enforcement effects (PL-M5b sub-task 7; sim-core `EffectType`, `EffectRegistry`; TST
ADR-0005: the engine disposes). A case's outcome is a list of `Effect`s; the registry
validates (clamps) every one before anything changes.

The registry holds PL-M5a's three types (`add_heat`, `plaza_control`, `plaza_loyalty`) and
five new ones:

- `raid_site` (a site; `equipment` 0 or 1, `paused_months`, `product_share_bp`): the site's
  product at home is partly seized; with equipment seized the site closes and its book value
  is written off (PL-M3b's close), otherwise it makes nothing for `paused_months`.
- `arrest` (a member): PL-M1b's `lose_member(..., "arrested")`. The leader is refused: the
  leader's arrest is `custody`.
- `interdict_route` (an open route; `months`): its seizure odds rise until then.
- `seize_assets` (0, a front id or a product id; `kind`, `share_bp`): PL-M4's `seize`.
- `custody` (the leader; `case_id`): the leader is held until the case ends.

Two of them move money (`raid_site` with equipment, `seize_assets`). `EffectType.apply`
returns state only (PL-M5a report, point 4), so those two are validated by the registry and
applied by `apply_outcome`, which calls PL-M3b's close and PL-M4's `seize` and returns their
entries; nothing in `apply` posts an entry. Every other type applies through the registry.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.interfaces import Effect, EffectRegistry, clamp_param
from simcore.kernel.errors import InvalidEffectError
from simcore.kernel.ledger import LedgerBalances, LedgerEntry
from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.agency_data import BP
from plaza.sim.agency_state import Enforcement, Hold
from plaza.sim.books_state import Books, SeizureKind
from plaza.sim.data_models import GameData
from plaza.sim.effects import AddHeat, PlazaControl, PlazaLoyalty, _int_param, _str_param
from plaza.sim.logistics_state import Logistics
from plaza.sim.supply_state import Supply

RAID_SITE: Final = "raid_site"
ARREST: Final = "arrest"
INTERDICT_ROUTE: Final = "interdict_route"
SEIZE_ASSETS: Final = "seize_assets"
CUSTODY: Final = "custody"
MONEY_TYPES: Final = (RAID_SITE, SEIZE_ASSETS)
SEIZE_KINDS: Final[tuple[SeizureKind, ...]] = ("dirty_cash", "clean_cash", "front", "product")


class RaidSite:
    name = RAID_SITE

    def __init__(self, data: GameData) -> None:
        o = data.balance.agency.outcomes
        self._months = o.paused_months
        self._share = data.balance.agency.effects.max_share_bp

    def validate(self, effect: Effect) -> Effect:
        effect = clamp_param(effect, "equipment", 0, 1)
        _int_param(effect, "equipment")
        _int_param(effect, "paused_months")
        _int_param(effect, "product_share_bp")
        effect = clamp_param(effect, "paused_months", 0, self._months)
        return clamp_param(effect, "product_share_bp", 0, self._share)

    def apply(self, state: CoreState, effect: Effect) -> CoreState:
        """State only (the pause); the money side is `apply_outcome`'s."""
        site = state.sub(Supply).site(effect.target)
        if site is None:
            raise InvalidEffectError(f"raid_site: no site {effect.target}")
        months = _int_param(effect, "paused_months")
        if _int_param(effect, "equipment") or months <= 0:
            return state
        enf = state.sub(Enforcement)
        holds = [h for h in enf.paused_sites if h.target_id != site.id]
        holds.append(Hold(site.id, state.turn + months - 1))
        return state.with_sub(
            replace(enf, paused_sites=tuple(sorted(holds, key=lambda h: h.target_id)))
        )


class Arrest:
    name = ARREST

    def validate(self, effect: Effect) -> Effect:
        return effect

    def apply(self, state: CoreState, effect: Effect) -> CoreState:
        return arrest_member(state, effect.target)[0]


def arrest_member(state: CoreState, person_id: int) -> tuple[CoreState, LogItem]:
    from plaza.sim.recruitment import commit, holder_of, lose_member
    from plaza.sim.state import PLAYER_ORG_ID
    from plaza.sim.structure import root_leader, tidy

    if person_id == root_leader(state):
        raise InvalidEffectError("arrest: the leader is taken into custody, not lost")
    try:
        h, item = lose_member(holder_of(state), PLAYER_ORG_ID, person_id, "arrested")
    except Exception as exc:  # an inactive member: the engine refuses the effect
        raise InvalidEffectError(f"arrest: {exc}") from exc
    return tidy(commit(state, h)), item


class InterdictRoute:
    name = INTERDICT_ROUTE

    def __init__(self, data: GameData) -> None:
        self._months = data.balance.agency.outcomes.interdict_months

    def validate(self, effect: Effect) -> Effect:
        _int_param(effect, "months")
        return clamp_param(effect, "months", 0, self._months)

    def apply(self, state: CoreState, effect: Effect) -> CoreState:
        if not any(r.route_id == effect.target for r in state.sub(Logistics).routes):
            raise InvalidEffectError(f"interdict_route: route {effect.target} is not open")
        enf = state.sub(Enforcement)
        holds = [h for h in enf.interdicted if h.target_id != effect.target]
        holds.append(Hold(effect.target, state.turn + _int_param(effect, "months") - 1))
        return state.with_sub(
            replace(enf, interdicted=tuple(sorted(holds, key=lambda h: h.target_id)))
        )


class SeizeAssets:
    name = SEIZE_ASSETS

    def __init__(self, data: GameData) -> None:
        self._share = data.balance.agency.effects.max_share_bp

    def validate(self, effect: Effect) -> Effect:
        kind = _str_param(effect, "kind")
        if kind not in SEIZE_KINDS:
            raise InvalidEffectError(f"seize_assets: unknown kind {kind!r}")
        _int_param(effect, "share_bp")
        return clamp_param(effect, "share_bp", 0, self._share if kind != "front" else BP)

    def apply(self, state: CoreState, effect: Effect) -> CoreState:
        """Never applied here: money moves only through `apply_outcome`."""
        raise InvalidEffectError("seize_assets moves money: apply it with apply_outcome")


class Custody:
    name = CUSTODY

    def validate(self, effect: Effect) -> Effect:
        _int_param(effect, "case_id")
        return effect

    def apply(self, state: CoreState, effect: Effect) -> CoreState:
        from plaza.sim.structure import root_leader

        if effect.target != root_leader(state):
            raise InvalidEffectError("custody: only the leader is held in custody")
        enf = state.sub(Enforcement)
        if enf.in_custody:
            return state
        return state.with_sub(
            replace(enf, custody_case=_int_param(effect, "case_id"), custody_since=state.turn)
        )


def enforcement_effects(data: GameData) -> EffectRegistry:
    """`ENFORCEMENT_EFFECTS` (sub-task 7): PL-M5a's three types and the five new ones, their
    bounds from the balance."""
    heat = data.balance.heat
    return EffectRegistry(
        (
            AddHeat(heat),
            PlazaControl(heat),
            PlazaLoyalty(heat),
            RaidSite(data),
            Arrest(),
            InterdictRoute(data),
            SeizeAssets(data),
            Custody(),
        )
    )


@dataclass(frozen=True, slots=True)
class Applied:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]
    arrested: tuple[int, ...]
    site_closed: bool


def apply_outcome(
    state: CoreState,
    effects: list[Effect],
    registry: EffectRegistry,
    data: GameData,
    balances: LedgerBalances,
) -> Applied:
    """Validate every effect, then apply them in order: the money types through PL-M3b's
    close and PL-M4's `seize` (their entries returned), an arrest through `lose_member` (its
    log returned), the rest through the registry."""
    from plaza.sim.fronts import balance_of
    from plaza.sim.seizure import seize
    from plaza.sim.supply_actions import CloseSite, close_site

    checked = [registry.validate(e) for e in effects]
    entries: list[LedgerEntry] = []
    logs: list[LogItem] = []
    arrested: list[int] = []
    closed = False
    for e in checked:
        params = dict(e.params)
        if e.type == SEIZE_ASSETS:
            kind = str(params["kind"])
            share = int(params["share_bp"])
            if kind == "front":
                if state.sub(Books).front(e.target) is None:
                    continue
                out = seize(state, balances, "front", e.target, 0, data)
            elif kind == "product":
                product = next((p for p in data.products.products if p.id == e.target), None)
                lots = 0 if product is None else state.sub(Supply).stock_of(product.key).lots
                out = seize(state, balances, "product", e.target, lots * share // BP, data)
            else:
                from plaza.sim.books import CLEAN_CASH, DIRTY_CASH

                account = DIRTY_CASH if kind == "dirty_cash" else CLEAN_CASH
                amount = max(0, balance_of(balances, account)) * share // BP
                if amount <= 0:
                    continue  # nothing to seize: no entry, no line
                out = seize(state, balances, kind, 0, amount, data)  # type: ignore[arg-type]
            state = out.state
            entries += out.entries
            logs += out.log
        elif e.type == RAID_SITE:
            site = state.sub(Supply).site(e.target)
            if site is None:
                continue
            product = data.products.product(site.product)
            share = int(params["product_share_bp"])
            if product is not None and share > 0:
                lots = state.sub(Supply).stock_of(product.key).lots * share // BP
                out = seize(state, balances, "product", product.id, lots, data)
                state = out.state
                entries += out.entries
                logs += out.log
            if int(params["equipment"]):
                state, more, items = close_site(state, CloseSite(site.id), data, 0)
                entries += more
                logs += items
                closed = True
            else:
                state = registry.apply(state, (e,))
        elif e.type == ARREST:
            state, item = arrest_member(state, e.target)
            logs.append(item)
            arrested.append(e.target)
        else:
            state = registry.apply(state, (e,))
    return Applied(state, tuple(entries), tuple(logs), tuple(arrested), closed)
