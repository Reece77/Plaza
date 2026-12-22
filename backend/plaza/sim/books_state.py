"""The books sub-state (PL-M4; ADR PL-0003; spec 10): fronts, financiers and their loans, the
pay owed to members, the court records of seized clean assets, and the last theft. Rules live
in `plaza.sim.fronts`, `plaza.sim.financiers` and `plaza.sim.missed_pay`; this module only
holds the records, so `plaza.sim.state` can register it without importing the rules. Every
tuple is sorted by its id.

A financier's `patience` is a hidden true value (SC-0008): the player learns it only from the
financier's record of missed instalments, never from a view, a response or Explain.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.kernel.hidden import hidden_field

NEVER: Final = -1  # tunable-exempt: a turn field that has not happened

type LoanStatus = Literal["open", "repaid", "defaulted"]
# PL-M18: "leader_account", a share of the leader's account (the agency's trace; ADR PL-0021)
# PL-M19: "business", part of a lawful group business (a trace; ADR PL-0018)
type SeizureKind = Literal[
    "dirty_cash", "product", "front", "clean_cash", "leader_account", "business"
]


@dataclass(frozen=True, slots=True)
class Front:
    """A front in a held plaza (spec 10.2). `planned_cents` is the dirty cash the player wants
    it to take a month; it takes nothing while `turn < frozen_until`. `exposure_bp` (0-10,000)
    is stored for PL-M5's heat and shown as a band. The `last_*` fields record the last month
    for display and Explain."""

    id: int
    type: str
    plaza_id: int
    opened_turn: int
    book_value_cents: int
    planned_cents: int = 0
    exposure_bp: int = 0
    frozen_until: int = NEVER
    last_turn: int = NEVER
    last_revenue_cents: int = 0
    last_revenue_noise_bp: int = 0
    last_costs_cents: int = 0
    last_plausible_cents: int = 0
    last_ceiling_cents: int = 0
    last_available_cents: int = 0
    last_taken_cents: int = 0
    last_fee_cents: int = 0
    last_leakage_cents: int = 0
    last_arrived_cents: int = 0
    last_exposure_delta_bp: int = 0
    dirty_paid_cents: int = 0  # PL-M5a: dirty cash bridged to buy it (a heat source)
    last_audit_chance_bp: int = 0
    last_audited: bool = False
    last_penalty_cents: int = 0


@dataclass(frozen=True, slots=True)
class Financier:
    """A generated lender of dirty cash (spec 10.4) and its memory of this organisation:
    loans made and repaid, instalments missed, defaults and the last default's turn.
    `rate_bp` already carries the rises after defaults."""

    id: int
    name: str
    rate_bp: int
    limit_cents: int
    term_months: int
    patience: int = hidden_field()
    loans_made: int = 0
    loans_repaid: int = 0
    missed: int = 0
    defaults: int = 0
    last_default_turn: int = NEVER


@dataclass(frozen=True, slots=True)
class Loan:
    """Dirty cash advanced by a financier. Each month the instalment is `principal_share_cents`
    (the principal over the term, the last one taking the rest) plus the month's interest on
    the outstanding; a missed instalment adds its interest to the outstanding."""

    id: int
    financier_id: int
    opened_turn: int
    principal_cents: int
    outstanding_cents: int
    principal_share_cents: int
    months_left: int
    status: LoanStatus = "open"
    missed_in_row: int = 0
    last_turn: int = NEVER
    last_interest_cents: int = 0
    last_principal_cents: int = 0
    last_missed: bool = False


@dataclass(frozen=True, slots=True)
class PayOwed:
    """Pay a member was not paid (PL-M1b's follow-up): owed until dirty cash covers it."""

    person_id: int
    owed_cents: int
    months_owed: int


type UnpaidKind = Literal[
    "site_running", "site_supply", "cargo", "upkeep", "patronage", "influence", "research"
]  # fmt: skip  (influence: PL-M16; research: PL-M11)
UNPAID_KINDS: Final[tuple[UnpaidKind, ...]] = (
    "site_running",
    "site_supply",
    "cargo",
    "upkeep",
    "patronage",
    "influence",  # PL-M16: reach
    "research",  # PL-M11: a project's month (target: the node id)
)


@dataclass(frozen=True, slots=True)
class Unpaid:
    """PL-M10c (PL-M4 follow-up a; ADR PL-0003 amended): a cost a phase did not pay this month
    because dirty cash ran out. It is not owed: what it would have bought did not happen.
    `target` is the site, route or plaza id; `cents` what went unpaid."""

    kind: UnpaidKind
    target: int
    turn: int
    cents: int


@dataclass(frozen=True, slots=True)
class CourtRecord:
    """A seizure with its court record (ADR PL-0003 section 4)."""

    id: int
    turn: int
    kind: SeizureKind
    target: int  # a front id or a product id; 0 for cash
    amount_cents: int


@dataclass(frozen=True, slots=True)
class Books:
    fronts: tuple[Front, ...] = ()
    financiers: tuple[Financier, ...] = ()
    loans: tuple[Loan, ...] = ()
    owed: tuple[PayOwed, ...] = ()
    court_records: tuple[CourtRecord, ...] = ()
    next_front_id: int = 1
    next_loan_id: int = 1
    last_theft_turn: int = NEVER
    last_theft_chance_bp: int = 0
    last_theft_cents: int = 0
    cost_mark_cents: int = 0  # dirty costs posted, all time, at the last books phase
    last_month_costs_cents: int = 0  # dirty costs posted between the last two books phases
    unpaid: tuple[Unpaid, ...] = ()  # PL-M10c: the month's costs not paid, by (kind, target)

    def front(self, front_id: int) -> Front | None:
        return next((f for f in self.fronts if f.id == front_id), None)

    def financier(self, financier_id: int) -> Financier | None:
        return next((f for f in self.financiers if f.id == financier_id), None)

    def loan(self, loan_id: int) -> Loan | None:
        return next((ln for ln in self.loans if ln.id == loan_id), None)

    def owed_to(self, person_id: int) -> PayOwed | None:
        return next((o for o in self.owed if o.person_id == person_id), None)

    def fronts_at(self, plaza_id: int) -> tuple[Front, ...]:
        return tuple(f for f in self.fronts if f.plaza_id == plaza_id)

    def put_front(self, front: Front) -> Books:
        rest = [f for f in self.fronts if f.id != front.id]
        rest.append(front)
        return replace(self, fronts=tuple(sorted(rest, key=lambda f: f.id)))

    def drop_front(self, front_id: int) -> Books:
        return replace(self, fronts=tuple(f for f in self.fronts if f.id != front_id))

    def put_financier(self, financier: Financier) -> Books:
        rest = [f for f in self.financiers if f.id != financier.id]
        rest.append(financier)
        return replace(self, financiers=tuple(sorted(rest, key=lambda f: f.id)))

    def put_loan(self, loan: Loan) -> Books:
        rest = [ln for ln in self.loans if ln.id != loan.id]
        rest.append(loan)
        return replace(self, loans=tuple(sorted(rest, key=lambda ln: ln.id)))

    def with_unpaid(self, kinds: tuple[UnpaidKind, ...], unpaid: tuple[Unpaid, ...]) -> Books:
        """Replace the records of `kinds` with this month's (PL-M10c): each gate writes its own."""
        kept = [u for u in self.unpaid if u.kind not in kinds]
        kept += [u for u in unpaid if u.cents > 0]
        return replace(self, unpaid=tuple(sorted(kept, key=lambda u: (u.kind, u.target))))

    def unpaid_of(self, kind: UnpaidKind, target: int, turn: int) -> int:
        return sum(
            u.cents for u in self.unpaid if (u.kind, u.target, u.turn) == (kind, target, turn)
        )

    def with_owed(self, owed: tuple[PayOwed, ...]) -> Books:
        kept = (o for o in owed if o.owed_cents > 0)
        return replace(self, owed=tuple(sorted(kept, key=lambda o: o.person_id)))

    def add_record(self, record: CourtRecord) -> Books:
        return replace(self, court_records=(*self.court_records, record))

    @property
    def debt_cents(self) -> int:
        return sum(ln.outstanding_cents for ln in self.loans if ln.status != "repaid")

    @property
    def pay_owed_cents(self) -> int:
        return sum(o.owed_cents for o in self.owed)
