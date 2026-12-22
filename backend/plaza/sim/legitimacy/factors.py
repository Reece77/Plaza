"""What the fronts' month reads from the lawful group (PL-M19; ADR PL-0018 sections 2-3): a
business's revenue at its level, its audit factor from nearness and the era, and whether an
audit finds anything. Imports no rules, so `plaza.sim.fronts` can read it. A front outside the
group gets the untouched values, so with no group the fronts' month is unchanged."""

from __future__ import annotations

from dataclasses import dataclass

from simcore.kernel.calendar import turn_to_ym
from simcore.state import CoreState

from plaza.sim.legitimacy.config import BP, LegitimacyBalance
from plaza.sim.legitimacy.state import Legitimacy


@dataclass(frozen=True, slots=True)
class FrontFactors:
    revenue_bp: int = BP
    audit_bp: int = BP
    finding_bp: int = BP  # of the audits, the share that finds something


UNTOUCHED = FrontFactors()


def revenue_bp(bal: LegitimacyBalance, level: int) -> int:
    """Level 1 earns the type's revenue; each further level adds its smaller share."""
    return BP + sum(bal.level_return_bp[: max(0, level - 1)])


def scrutiny_bp(bal: LegitimacyBalance, nearness_bp: int, year: int) -> int:
    """The factor on a group business's audit chance: nearness, then the era."""
    near = BP + bal.scrutiny.nearness_extra_bp * nearness_bp // BP
    return near * bal.scrutiny.era_bp(year) // BP


def finding_bp(bal: LegitimacyBalance, clean_months: int) -> int:
    """An audit of a business with no clean record finds something, as any front's does; the
    share falls in a line to the floor as the clean clock fills."""
    done = min(clean_months, bal.clean_months)
    return BP - (BP - bal.scrutiny.finding_floor_bp) * done // bal.clean_months


def year_of(state: CoreState) -> int:
    return turn_to_ym(state.turn, state.meta.start_ym)[0]


def front_factors(state: CoreState, bal: LegitimacyBalance, front_id: int) -> FrontFactors:
    group = state.sub(Legitimacy)
    business = group.business(front_id)
    if business is None:
        return UNTOUCHED
    return FrontFactors(
        revenue_bp(bal, business.level(state.turn)),
        scrutiny_bp(bal, group.nearness_bp, year_of(state)),
        finding_bp(bal, business.clean_months),
    )
