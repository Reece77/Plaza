"""What an owner's move is, what it commits, and how a waiting proposal's action is rebuilt
(PL-M17; ADR PL-0017 section 3; TST formulas.md 40.2, PATTERN from TST
`backend/tst/sim/automation/limits.py` at `47e366d9`).

A move is one of the player's own actions (`plaza.sim.actions`), taken by an owner. Its
**commitment** is measured in dirty cash at home: its cost over the next 12 months plus each
fixed obligation it creates, read from what the screens show (a site's last supply bill, a
front's fee and leakage, a route's last cash-run cost, an offer's price and toll, the market
rate of the role a plan hires). A move that frees money commits nothing.
"""

from __future__ import annotations

from dataclasses import fields
from functools import cache
from typing import Any, Final

from simcore.kernel.ledger import LedgerBalances
from simcore.state import CoreState

from plaza.sim import actions as player
from plaza.sim.automation.state import ParamValue
from plaza.sim.books_actions import BOOKS_ACTION_TYPES, BuyFront, Repay, SetLaundering
from plaza.sim.books_state import Books
from plaza.sim.conflict_actions import CONFLICT_ACTION_TYPES
from plaza.sim.council_actions import COUNCIL_ACTION_TYPES
from plaza.sim.data_models import GameData
from plaza.sim.enforcement_actions import ENFORCEMENT_ACTION_TYPES
from plaza.sim.events_actions import EVENTS_ACTION_TYPES
from plaza.sim.imports_actions import IMPORTS_ACTION_TYPES, BuyImport, plan_purchase
from plaza.sim.logistics_actions import LOGISTICS_ACTION_TYPES, SetRouteCash
from plaza.sim.logistics_state import Logistics
from plaza.sim.org_actions import ORG_ACTION_TYPES, OpenPlan
from plaza.sim.supply import tier_of
from plaza.sim.supply_actions import SUPPLY_ACTION_TYPES, OpenSite, SetSitePlan, UpgradeSite
from plaza.sim.supply_state import Supply
from plaza.sim.territory_actions import TERRITORY_ACTION_TYPES

BP: Final = 10_000  # tunable-exempt: basis points in one
MONTHS: Final = 12  # tunable-exempt: a commitment's horizon (TST 40.2), a calendar year
PLAN_RANK: Final = "member"  # tunable-exempt: the rank a hiring plan's recruits are priced at
PLAYER_KINDS: Final = (
    player.OpenSearch,
    player.CloseSearch,
    player.Meet,
    player.Check,
    player.MakeOffer,
    player.WithdrawOffer,
    player.SetPayPolicy,
    player.Promote,
    player.ChangeRole,
)


def kind_of(cls: type[Any]) -> str:
    return str(cls.__dataclass_fields__["kind"].default)


@cache
def action_types() -> dict[str, type[Any]]:
    """Every action kind of the dispatcher, by kind."""
    groups = (
        PLAYER_KINDS,
        ORG_ACTION_TYPES,
        TERRITORY_ACTION_TYPES,
        SUPPLY_ACTION_TYPES,
        BOOKS_ACTION_TYPES,
        LOGISTICS_ACTION_TYPES,
        COUNCIL_ACTION_TYPES,
        ENFORCEMENT_ACTION_TYPES,
        EVENTS_ACTION_TYPES,
        CONFLICT_ACTION_TYPES,
        IMPORTS_ACTION_TYPES,
    )
    return {kind_of(t): t for group in groups for t in group}


def _flat(value: object) -> ParamValue:
    if value is None or isinstance(value, (bool, int, str)):
        return value
    raise TypeError(f"an owner's move holds only flat fields, not {type(value).__name__}")


def params_of(action: Any) -> tuple[tuple[str, ParamValue], ...]:
    """An action's fields without `kind`, sorted, each a flat scalar: what a proposal keeps."""
    out = []
    for f in fields(action):
        if f.name == "kind":
            continue
        value = getattr(action, f.name)
        if isinstance(value, tuple):  # suppliers (slot, id) pairs: kept as text "slot=id;..."
            value = ";".join(f"{k}={v}" for k, v in value)
        out.append((f.name, _flat(value)))
    return tuple(sorted(out))


def rebuild(kind: str, params: tuple[tuple[str, ParamValue], ...]) -> Any:
    """The action a proposal waits with, rebuilt from its kind and fields."""
    cls = action_types()[kind]
    values: dict[str, Any] = dict(params)
    if cls is SetSitePlan and isinstance(values.get("suppliers"), str):
        text = str(values["suppliers"])
        pairs = [p.split("=") for p in text.split(";") if p]
        values["suppliers"] = tuple((k, int(v)) for k, v in pairs)
    return cls(**values)


def _site_plan(state: CoreState, action: SetSitePlan) -> int:
    site = next((s for s in state.sub(Supply).sites if s.id == action.site_id), None)
    if site is None or action.plan_pct <= site.plan_pct or site.plan_pct <= 0:
        return 0
    more = site.last_supply_cents * (action.plan_pct - site.plan_pct) // site.plan_pct
    return MONTHS * more


def _laundering(state: CoreState, data: GameData, action: SetLaundering) -> int:
    front = state.sub(Books).front(action.front_id)
    if front is None:
        return 0
    ftype = data.front_types.by_key(front.type)
    more = action.amount_cents - front.planned_cents
    if ftype is None or more <= 0:
        return 0
    return MONTHS * more * (ftype.fee_bp + ftype.leakage_bp) // BP


def _route_cash(state: CoreState, action: SetRouteCash) -> int:
    route = state.sub(Logistics).route(action.route_id)
    if route is None or route.cash or not action.cash:
        return 0
    return MONTHS * route.last_cash_cost_cents


def _plan(data: GameData, action: OpenPlan) -> int:
    pay = data.balance.pay
    rate = pay.rank_rate_cents.get(PLAN_RANK, 0) * pay.role_factor(action.role) // BP
    return MONTHS * rate * action.target * action.ratio_bp // BP


def commitment(state: CoreState, data: GameData, action: Any, balances: LedgerBalances) -> int:
    """The move's commitment in dirty cash, cents (TST 40.2, in Plaza's money)."""
    del balances  # the books' balances are read by the actions themselves
    match action:
        case SetSitePlan():
            return _site_plan(state, action)
        case SetLaundering():
            return _laundering(state, data, action)
        case SetRouteCash():
            return _route_cash(state, action)
        case OpenPlan():
            return _plan(data, action)
        case Repay():
            return max(0, action.amount_cents)
        case BuyImport():
            c = plan_purchase(state, action, data).consignment
            return c.lots * c.price_cents + c.toll_cents
        case OpenSite():
            return tier_of(data, action.tier).setup_cents
        case UpgradeSite():
            site = state.sub(Supply).site(action.site_id)
            if site is None:
                return 0
            step = tier_of(data, action.tier).setup_cents - tier_of(data, site.tier).setup_cents
            return max(0, step)
        case BuyFront():
            ftype = data.front_types.by_key(action.front_type)
            return 0 if ftype is None else ftype.price_cents
    amount = getattr(action, "amount_cents", 0)
    return max(0, amount) if isinstance(amount, int) else 0
