"""Explain for a precursor's cost, scheduling risk and tracking, and for a family's lead
(PL-M12; ADR PL-0022): the base, each control in force and the cap, summing to the value."""

from __future__ import annotations

from typing import Final, Literal

from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.errors import SupplyRuleError
from plaza.sim.precursors.config import BP
from plaza.sim.precursors.race import lead_bp, lead_months_left
from plaza.sim.precursors.timeline import EraNow, Step, era_now, shown_name
from plaza.sim.precursors.views import month_label
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply_views import SupplyExplain, SupplyExplainLine, Unit

type Term = Literal["cost", "risk", "tracking"]

TERMS: Final[tuple[Term, ...]] = ("cost", "risk", "tracking")
BASES: Final[dict[Term, tuple[str, Unit]]] = {
    "cost": ("Base cost a unit", "cents"),
    "risk": ("Base scheduling risk", "bp"),
    "tracking": ("Base tracking", "count"),
}


def _step_label(step: Step) -> str:
    what = "Listing" if step.kind == "listing" else "Tightening"
    made = ", generated" if step.generated else ""
    return f"{what} in force from {month_label(step.lands)}{made}"


def _term(now: EraNow, key: str, term: Term) -> SupplyExplain:
    bal = now.data.balance.eras
    base, terms = now.data.precursors.by_key(key), now.terms(key)
    assert base is not None, key
    start = {"cost": base.cost_cents, "risk": base.scheduling_risk_bp, "tracking": base.tracking}
    total = {"cost": terms.cost_cents, "risk": terms.risk_bp, "tracking": terms.tracking}[term]
    text, unit = BASES[term]
    lines = [SupplyExplainLine(text, start[term], unit)]
    for step in now.line.steps_of(key):
        add = bal.step(step.kind)
        if add is None or step.lands > now.ym:
            continue
        size = {
            "cost": base.cost_cents * add.cost_bp // BP,
            "risk": add.risk_bp,
            "tracking": add.tracking,
        }[term]
        lines.append(SupplyExplainLine(_step_label(step), size, unit))
    over = total - sum(x.value for x in lines)
    if over:
        lines.append(SupplyExplainLine("Held at the cap", over, unit))
    cap: dict[Term, tuple[int, Unit]] = {
        "cost": (base.cost_cents * bal.cost_cap_bp // BP, "cents"),
        "risk": (bal.risk_cap_bp, "bp"),
        "tracking": (5, "count"),  # tunable-exempt: ratings run 1-5
    }
    notes = (SupplyExplainLine("The most it reaches", *cap[term]),)
    name = shown_name(now.data, now.line, key, now.ym)
    return SupplyExplain(name, term, total, unit, "add", tuple(lines), notes)


def explain_lead(state: CoreState, data: GameData, family: str) -> SupplyExplain:
    """The player's output factor in the family from being first through."""
    fam = data.process_families.by_key(family)
    assert fam is not None, family
    bal = data.balance.eras
    total = lead_bp(state, data, PLAYER_ORG_ID, family)
    lines = [SupplyExplainLine("Output without a lead", BP, "bp")]
    if total != BP:
        lines.append(SupplyExplainLine("First through", total - BP, "bp"))
    left = lead_months_left(state, data, PLAYER_ORG_ID, family)
    notes = (
        SupplyExplainLine("What the first through gains", bal.lead_output_bp, "bp"),
        SupplyExplainLine("Months it lasts at most", bal.lead_months, "count"),
        SupplyExplainLine("Months of your lead left", left, "count"),
    )
    return SupplyExplain(fam.name, "lead", total, "bp", "add", tuple(lines), notes)


def explain_era(state: CoreState, data: GameData, key: str) -> tuple[SupplyExplain, ...]:
    """A precursor's cost, risk and tracking, or a substitution family's lead."""
    now = era_now(state, data)
    if key in now.line.windows and now.line.announced(key, now.ym):
        return (explain_lead(state, data, key),)
    if data.precursors.by_key(key) is not None and now.line.in_trade(key, now.ym):
        return tuple(_term(now, key, term) for term in TERMS)
    raise SupplyRuleError(f"nothing to explain for {key!r}")
