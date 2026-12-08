"""Plaza's two books on sim-core's multi-book ledger (ADR PL-0003; SC-0004).

`dirty` holds every trafficking income and cost; `clean` holds fronts, legitimate assets and
the leader's lawful wealth. Every entry belongs to one book and only a laundering bridge
crosses them: the dirty book sends the whole amount, the clean book receives it less
leakage (sim-core's `bridge_transfer`). From PL-M4 there is one bridge per front type
(`launder.<type>`, Reece's decision 2), each with its type's leakage from front_types.yaml;
the fee is a separate dirty-book cost (`D5910_laundering_fees`, `plaza.sim.fronts`).

Every book has a prefix (`D` dirty, `C` clean) and `clean` is the chart's `default_book`
(sim-core 0.4), so an account no prefix claims is refused by the chart itself and a mistyped
code cannot fall silently into a book. `check_declared` still refuses any account
accounts.yaml does not list in the entry's book.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Final

from simcore.kernel.errors import BookError
from simcore.kernel.ledger import (
    Book,
    BookBridge,
    Chart,
    LedgerBalances,
    LedgerEntry,
    account_balance,
)
from simcore.kernel.money import Cents

from plaza.sim.data_models import Accounts, AccountType, GameData

# Account codes the engine posts to (accounts.yaml names them all; never renumber).
DIRTY_CASH: Final = "D1000_cash"
DIRTY_EQUITY: Final = "D3000_leader_equity"
DIRTY_LAUNDERED_OUT: Final = "D5900_laundered_out"
CLEAN_CASH: Final = "C1000_cash"
CLEAN_LAUNDERED_IN: Final = "C4900_laundered_in"

DIRTY: Final = "dirty"
CLEAN: Final = "clean"
LAUNDER: Final = "launder"  # the prefix of every laundering bridge


def chart(data: GameData) -> Chart:
    """The chart of books, with one laundering bridge per front type (PL-M4) and the rivals'
    (PL-M7a)."""
    return Chart(
        books=(Book(CLEAN, "C", owner="entity"), Book(DIRTY, "D", owner="entity")),
        default_book=CLEAN,
        bridges=(
            *(
                BookBridge(
                    t.bridge,
                    from_book=DIRTY,
                    to_book=CLEAN,
                    from_account=DIRTY_CASH,
                    from_contra=DIRTY_LAUNDERED_OUT,
                    to_account=CLEAN_CASH,
                    to_contra=CLEAN_LAUNDERED_IN,
                    leakage_bp=t.leakage_bp,
                )
                for t in data.front_types.types
            ),
            rival_bridge(data),  # PL-M7a: every rival launders across one bridge
        ),
    )


def rival_bridge(data: GameData) -> BookBridge:
    """PL-M7a: the rivals' laundering at lower fidelity, one declared bridge for all."""
    return BookBridge(
        f"{LAUNDER}.rival",
        from_book=DIRTY,
        to_book=CLEAN,
        from_account=DIRTY_CASH,
        from_contra=DIRTY_LAUNDERED_OUT,
        to_account=CLEAN_CASH,
        to_contra=CLEAN_LAUNDERED_IN,
        leakage_bp=data.balance.rivals.flows.launder_leakage_bp,
    )


def is_laundering(code: str) -> bool:
    """A bridge code that is a laundering bridge (the only kind Plaza declares)."""
    return code.startswith(f"{LAUNDER}.")


def check_declared(entries: Iterable[LedgerEntry], accounts: Accounts) -> None:
    """Refuse an entry naming an account accounts.yaml does not declare. Which book an
    account belongs to is the chart's own check (every book has a prefix, sim-core 0.4)."""
    declared = accounts.by_code()
    for entry in entries:
        for line in entry.lines:
            if line.account not in declared:
                raise BookError(f"entry {entry.memo!r}: account {line.account} is not declared")


def cash(balances: LedgerBalances, entity_id: int) -> tuple[Cents, Cents]:
    """(dirty cash, clean cash) for one entity."""
    return (
        account_balance(balances, entity_id, DIRTY_CASH),
        account_balance(balances, entity_id, CLEAN_CASH),
    )


def totals_by_type(
    balances: LedgerBalances, entity_id: int, accounts: Accounts, book: str
) -> Mapping[AccountType, Cents]:
    """One book's balances summed by account type, debit positive (the accounting equation:
    asset + cost + liability + equity + income == 0, i.e. assets = liabilities + equity +
    current earnings, with credits negative)."""
    declared = accounts.by_code()
    out: dict[AccountType, Cents] = {
        "asset": 0,
        "liability": 0,
        "equity": 0,
        "income": 0,
        "cost": 0,
    }
    for (eid, code, _currency), amount in sorted(balances.items()):
        account = declared.get(code)
        if eid == entity_id and account is not None and account.book == book:
            out[account.type] += amount
    return out
