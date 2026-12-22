"""The group's rules (PL-M19; ADR PL-0018): counted wealth, the four conditions, nearness, the
traceable share and the trace's chance. Pure readings; nothing here changes state or draws.

`conditions` reads what the player knows: a case the player has not discovered never appears in
it (SC-0008). `hidden_cases` is read only at the end of a review, by the month.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.kernel.ledger import LedgerBalances, account_balance
from simcore.state import CoreState

from plaza.sim.agency_state import AgencyState, Enforcement, PlazaCase
from plaza.sim.books_state import Books
from plaza.sim.data_models import GameData
from plaza.sim.heat import band_name, band_of
from plaza.sim.heat_state import Heat
from plaza.sim.legitimacy.config import BP
from plaza.sim.legitimacy.factors import year_of
from plaza.sim.legitimacy.state import NEVER, Business, Legitimacy, Mark
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person

LAUNDERED_IN: Final = "C4900_laundered_in"
FRONT_REVENUE: Final = "C4000_front_revenue"
FRONT_COSTS: Final = "C5000_front_costs"
MONTHS_PER_YEAR: Final = 12  # tunable-exempt: the calendar
CAPABILITY: Final = "financial_intelligence"

type ConditionKey = str
CONDITION_KEYS: Final = ("wealth", "clean_years", "heat", "case")


# --- wealth --------------------------------------------------------------------------------------


def value_cents(state: CoreState, business: Business) -> int:
    """A business's book value: its front's price and every level paid for."""
    front = state.sub(Books).front(business.front_id)
    return business.built_cents + (0 if front is None else front.book_value_cents)


def group_value_cents(state: CoreState) -> int:
    return sum(value_cents(state, b) for b in state.sub(Legitimacy).businesses)


def seasoned_cents(state: CoreState, data: GameData, business: Business) -> int:
    """The front's price and the levels that have stood `season_months`."""
    since = state.turn - data.balance.legitimacy.season_months
    front = state.sub(Books).front(business.front_id)
    levels = sum(lv.cost_cents for lv in business.levels if lv.done_turn <= since)
    return levels + (0 if front is None else front.book_value_cents)


def counted_cents(state: CoreState, data: GameData, business: Business) -> int:
    if business.clean_months < data.balance.legitimacy.clean_months:
        return 0
    return seasoned_cents(state, data, business)


# --- the conditions ------------------------------------------------------------------------------


def leader_cases(state: CoreState) -> tuple[PlazaCase, ...]:
    """Every open case on the leader, known to the player or not: one on them, one that names
    them, or the one holding them."""
    enf = state.sub(Enforcement)
    leader = player_person(state)
    return tuple(
        pc
        for pc in enf.open_cases()
        if pc.kind != "rival"
        and (
            pc.leader_named
            or (pc.kind == "person" and pc.target_id == leader)
            or pc.id == enf.custody_case
        )
    )


def known_cases(state: CoreState) -> tuple[PlazaCase, ...]:
    held = state.sub(Enforcement).custody_case
    return tuple(pc for pc in leader_cases(state) if pc.discovered or pc.id == held)


def hidden_cases(state: CoreState) -> tuple[PlazaCase, ...]:
    known = {pc.id for pc in known_cases(state)}
    return tuple(pc for pc in leader_cases(state) if pc.id not in known)


@dataclass(frozen=True, slots=True)
class Condition:
    """One condition as the player knows it: `value` of `needed`, and the shown word."""

    key: ConditionKey
    met: bool
    value: int
    needed: int
    text: str = ""


def conditions(state: CoreState, data: GameData) -> tuple[Condition, ...]:
    """The four, in PL-0018's order, from shown facts only. Wealth is
    what the group's businesses hold; "years clean" is the clock behind the threshold: taking
    the longest clocks first until their value reaches it, the least clock among them (among
    all, while the value falls short). Both are met exactly when businesses clean for
    `clean_months` hold the threshold."""
    bal = data.balance.legitimacy
    businesses = state.sub(Legitimacy).businesses
    held = sum(seasoned_cents(state, data, b) for b in businesses)
    months, value = 0, 0
    for b in sorted(businesses, key=lambda b: (-b.clean_months, b.front_id)):
        months = b.clean_months
        value += seasoned_cents(state, data, b)
        if value >= bal.threshold_cents:
            break
    heat = state.sub(Heat).org_bp
    known = known_cases(state)
    custody = state.sub(Enforcement).in_custody
    return (
        Condition("wealth", held >= bal.threshold_cents, held, bal.threshold_cents),
        Condition(
            "clean_years",
            months >= bal.clean_months,
            min(months, bal.clean_months),
            bal.clean_months,
        ),
        Condition(
            "heat",
            band_of(data.balance.heat, heat) == 0,
            0,
            0,
            band_name(data.balance.heat, heat),
        ),
        Condition(
            "case",
            not known and not custody,
            len(known),
            0,
            "in custody" if custody else ("open case" if known else "none known"),
        ),
    )


def broken(state: CoreState, data: GameData) -> tuple[ConditionKey, ...]:
    return tuple(c.key for c in conditions(state, data) if not c.met)


# --- nearness and tracing ------------------------------------------------------------------------


def nearness_bp(state: CoreState, data: GameData) -> int:
    """The group's value over the threshold, times its value-weighted clean clock over the
    clean months, each capped at one; everything during a review."""
    group = state.sub(Legitimacy)
    if group.in_review:
        return BP
    bal = data.balance.legitimacy
    total = weighted = 0
    for b in group.businesses:
        value = value_cents(state, b)
        total += value
        weighted += value * min(b.clean_months, bal.clean_months)
    if total <= 0:
        return 0
    wealth = min(BP, total * BP // bal.threshold_cents)
    return wealth * (weighted * BP // (total * bal.clean_months)) // BP


def running_mark(turn: int, balances: LedgerBalances) -> Mark:
    def of(code: str) -> int:
        return account_balance(balances, PLAYER_ORG_ID, code)

    return Mark(turn, -of(LAUNDERED_IN), -of(FRONT_REVENUE) - of(FRONT_COSTS))


def traceable_share_bp(marks: tuple[Mark, ...], now: Mark, window_years: int) -> int:
    """Of the window's clean inflow, the part received from the dirty book. A save with no mark
    from before the window counts from its start."""
    since = now.turn - window_years * MONTHS_PER_YEAR
    base = next((m for m in reversed(marks) if m.turn <= since), Mark(NEVER, 0, 0))
    laundered = max(0, now.laundered_cents - base.laundered_cents)
    lawful = max(0, now.lawful_cents - base.lawful_cents)
    total = laundered + lawful
    return laundered * BP // total if total > 0 else 0


def trace_chance_bp(state: CoreState, data: GameData, nearness: int, traceable: int) -> int:
    """A month's chance that a trace lands on the group."""
    bal = data.balance.legitimacy
    chance = bal.trace.base_bp * nearness // BP * traceable // BP
    chance = chance * (BP + bal.trace.per_level_bp * state.sub(AgencyState).level(CAPABILITY)) // BP
    return min(BP, chance * bal.scrutiny.era_bp(year_of(state)) // BP)


def refreshed(state: CoreState, data: GameData, now: Mark | None = None) -> CoreState:
    """The group's nearness, traceable share and next month's trace chance, read again."""
    group = state.sub(Legitimacy)
    near = nearness_bp(state, data) if group.founded else 0
    share = group.traceable_bp
    if now is not None:
        share = traceable_share_bp(group.marks, now, data.balance.legitimacy.trace.window_years)
    chance = trace_chance_bp(state, data, near, share) if group.businesses else 0
    return state.with_sub(
        replace(group, nearness_bp=near, traceable_bp=share, trace_chance_bp=chance)
    )
