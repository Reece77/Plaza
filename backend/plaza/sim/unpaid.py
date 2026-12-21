"""Costs a phase could not pay (PL-M10c; PL-M4 question 6 and follow-up a; ADR PL-0003 amended).

From PL-M10c every dirty-book cost a phase spends on its own is limited by dirty cash, as
payroll and instalments were from PL-M4: production (a site's running cost, then its supply),
logistics (haul and tolls on cargo leaving) and territory (plaza upkeep, then patronage). Phase
order is spending order, and within a phase, id order. An unpaid cost is **not owed**: what it
would have bought does not happen (a site stands idle or makes less, cargo stays where it is,
a plaza's spending is lower). Each gate records what went unpaid on `Books.unpaid`, for Explain
and the month's report, and writes one report line. Nothing here draws.

Not gated here: payroll and instalments (gated since PL-M4), producers' bills (owed, with due
dates), a war's cost (paid as far as cash goes since PL-M7b), cash runs (paid from the cash
they carry home: gating them on home cash would strand cash away from home), the holders'
share, seizures, theft and audit penalties (losses, not choices), and player actions (they
refuse without the cash).
"""

from __future__ import annotations

from typing import Final

from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.books_state import Books, Unpaid, UnpaidKind
from plaza.sim.state import PLAYER_ORG_ID

COSTS_UNPAID: Final = "costs_unpaid"  # the month's report line, one a gate

WHAT: Final[dict[tuple[UnpaidKind, ...], str]] = {
    ("site_running", "site_supply"): "production",
    ("cargo",): "cargo",
    ("upkeep", "patronage"): "plaza spending",
    ("research",): "research",  # PL-M11
    ("influence",): "reach",  # PL-M16
}


def record_unpaid(
    state: CoreState, kinds: tuple[UnpaidKind, ...], unpaid: tuple[Unpaid, ...]
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """Keep the gate's records for the month (replacing last month's of the same kinds) and
    write its report line when anything went unpaid."""
    books = state.sub(Books)
    state = state.with_sub(books.with_unpaid(kinds, unpaid))
    paid_out = [u for u in unpaid if u.cents > 0]
    if not paid_out:
        return state, ()
    raw: dict[str, int | str] = {
        "what": WHAT[kinds],
        "items": len({(u.kind, u.target) for u in paid_out}),
        "cents": sum(u.cents for u in paid_out),
    }
    params = tuple(sorted(raw.items()))
    item = LogItem(
        turn=state.turn,
        entity_id=PLAYER_ORG_ID,
        kind=COSTS_UNPAID,
        message=", ".join(f"{k}={v}" for k, v in params),
        template=COSTS_UNPAID,
        params=params,
        link_kind="books",
        link_id=0,
    )
    return state, (item,)
