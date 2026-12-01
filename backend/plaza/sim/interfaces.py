"""Where Plaza's domain packages meet, as implementations of `simcore.interfaces`
(ADR PL-0001 section 5; SC-0006).

The cash KPIs (PL-M0): a `LedgerKpiProvider` (sim-core 0.4) reading the month's closing
balances, which the snapshot phase passes to `build_snapshot`. The members KPI (PL-M1a):
active headcount, read from the state.
"""

from __future__ import annotations

from collections.abc import Mapping

from simcore.interfaces import KpiValue
from simcore.kernel.ledger import LedgerBalances
from simcore.state import CoreState

from plaza.sim.books import cash
from plaza.sim.members import Members
from plaza.sim.recruitment import monthly_payroll_cents

DIRTY_CASH_KPI = "dirty_cash_cents"
CLEAN_CASH_KPI = "clean_cash_cents"
CASH_KPIS = (CLEAN_CASH_KPI, DIRTY_CASH_KPI)


class CashKpis:
    """Dirty cash and clean cash, in cents, at the month's close."""

    key = "cash"

    def ledger_kpis(
        self, state: CoreState, entity_id: int, balances: LedgerBalances
    ) -> Mapping[str, KpiValue]:
        del state
        dirty, clean = cash(balances, entity_id)
        return {DIRTY_CASH_KPI: dirty, CLEAN_CASH_KPI: clean}


MEMBERS_KPI = "members"


class MembersKpi:
    """Active headcount: every member on the entity's books, the leader included."""

    key = "members"

    def kpis(self, state: CoreState, entity_id: int) -> Mapping[str, KpiValue]:
        return {MEMBERS_KPI: len(state.sub(Members).active_ids(entity_id))}


PAYROLL_KPI = "payroll_cents"


class PayrollKpi:
    """The month's pay bill in cents (spec 10.3; PL-M1b): every member's monthly pay, as
    payroll posts it."""

    key = "payroll"

    def kpis(self, state: CoreState, entity_id: int) -> Mapping[str, KpiValue]:
        return {PAYROLL_KPI: monthly_payroll_cents(state, entity_id)}
