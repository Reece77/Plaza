"""PL-M7c sub-task 13: the imports reference player, for the calibration targets (brief
question 12).

PL-M3c's logistics reference player (`tests.logistics_reference`), which also:

- each month buys the cheapest cocaine offer, delivered to the plaza with the lowest toll
  among those its lots can move on from (Mazatlán, whose lots join the home stock, or a
  crossing one of its open routes passes), when the dirty cash at home covers the toll and the
  money already owed (the lots are paid for from their own sales, after they arrive);
- stops hiring while what it owes producers and a reserve for the next bill exceed its dirty
  cash (payroll would otherwise take what the producers are owed);
- from January 2007 runs a heroin small lab in its home plaza (held, in the producing region),
  worked by a crew of two;
- from January 2013 runs a fentanyl small lab in its home plaza, worked by a crew of two.

For each seed it records each product's market revenue by year (1 = 2006), from the markets'
monthly records. The targets (Decisions made): cocaine is the largest revenue line over
2006-2009, and heroin's share of revenue is lower in 2014-2016 than in 2010-2012.

Run `uv run python -m tests.imports_reference [seeds] > file` (CLAUDE.md rule 7).
"""

from __future__ import annotations

import sys
from collections import defaultdict

from simcore.state import CoreState
from simcore.turn import TurnResult

from plaza.loader import game_data
from plaza.sim.books import cash
from plaza.sim.data_models import GameData
from plaza.sim.imports import lane_terms
from plaza.sim.imports_actions import BuyImport
from plaza.sim.imports_state import Imports
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import active_units
from plaza.sim.supply_actions import AssignSiteCrew, OpenSite
from plaza.sim.supply_state import Supply
from tests.logistics_reference import HOME, TARGET, ReferenceGame

HEROIN_TURN = 12  # tunable-exempt: January 2007
FENTANYL_TURN = 84  # tunable-exempt: January 2013
YEARS = 11  # tunable-exempt: 2006-2016
RESERVE_CENTS = 5_000_000  # tunable-exempt: dirty cash kept for the next producer bill
MONTHS_PER_YEAR = 12  # tunable-exempt: the calendar
PRODUCTS = ("cannabis", "methamphetamine", "fentanyl", "heroin", "cocaine")


class ImportsGame(ReferenceGame):
    """The logistics reference player with imports and the two new labs."""

    rule = "owed"  # buy when dirty cash covers: "toll", "owed" (toll and money owed), "bill"

    def _lab(self, state: CoreState, product: str, family: str, name: str) -> CoreState:
        supply = state.sub(Supply)
        before = {s.id for s in supply.sites}
        state = self._try(state, OpenSite(HOME, "small_lab", "small_lab", product, family))
        new = [s.id for s in state.sub(Supply).sites if s.id not in before]
        if not new:
            return state
        state = self._try(state, CreateUnit("crew", name))
        unit = max(u.id for u in active_units(state))
        for pid in sorted(state.sub(Members).active_ids(PLAYER_ORG_ID))[-2:]:  # the newest two
            state = self._try(state, MoveMember(pid, unit))
        return self._try(state, AssignSiteCrew(new[0], unit))

    def _buy(self, state: CoreState) -> CoreState:
        data = self.data
        imp = state.sub(Imports)
        offers = sorted(
            (o for o in imp.offers if o.turn == state.turn), key=lambda o: o.price_cents
        )
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        owed = sum(p.cents for p in imp.payables)
        product = data.products.product(data.balance.imports.product)
        assert product is not None
        # only where its lots can move on: a producing-region plaza (the home stock) or a
        # plaza an open route passes
        passed = {
            k
            for r in state.sub(Logistics).routes
            for k in data.routes.route(r.route_id).path[1:]  # type: ignore[union-attr]
        }
        for offer in offers:
            choices = []
            for lane in data.routes.import_lanes:
                for key in lane.plazas:
                    plaza = data.plazas.plaza(key)
                    assert plaza is not None
                    if plaza.zone != "producing_region" and key not in passed:
                        continue
                    terms = lane_terms(state, data, lane, key)
                    choices.append((terms.toll_bp, terms.transit_months, lane.key, plaza.id))
            for toll_bp, _months, lane_key, plaza_id in sorted(choices):
                toll = offer.lots * product.ref_price_cents * toll_bp // 10_000
                need = toll
                if self.rule in ("owed", "bill"):
                    need += owed
                if self.rule == "bill":
                    need += offer.price_cents * offer.lots
                if need > dirty:
                    continue
                bought = self._try(state, BuyImport(offer.producer_id, lane_key, plaza_id))
                if bought is not state:
                    return bought
        return state

    def _hold_hiring(self, state: CoreState) -> None:
        """Stop hiring while the money owed to producers and a reserve for the next bill exceed
        the dirty cash at home: payroll would otherwise take what the producers are owed."""
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        owed = sum(p.cents for p in state.sub(Imports).payables)
        headcount = len(state.sub(Members).active_ids(PLAYER_ORG_ID))
        self.target = TARGET if owed + RESERVE_CENTS <= dirty else min(TARGET, headcount)

    def month(self) -> TurnResult:
        self._hold_hiring(self.state)
        if self.state.turn == HEROIN_TURN:
            self.state = self._lab(self.state, "heroin", "sierra_opium_era", "Heroin lab")
        if self.state.turn == FENTANYL_TURN:
            self.state = self._lab(self.state, "fentanyl", "synthetic_opioid_era", "Fentanyl lab")
        self.state = self._buy(self.state)
        return super().month()


def revenue_by_year(
    data: GameData, seed: int, years: int = YEARS
) -> tuple[dict[int, dict[str, int]], dict[str, int]]:
    """Each year's market revenue by product (cents), and the seizure readings: lots shipped
    and lost by cocaine imports and by methamphetamine on routes."""
    game = ImportsGame(data, seed)
    out: dict[int, dict[str, int]] = defaultdict(lambda: dict.fromkeys(PRODUCTS, 0))
    seized: dict[str, int] = defaultdict(int)
    for _ in range(years * MONTHS_PER_YEAR):
        if game.state.meta.status != "active":
            break
        turn = game.state.turn
        game.month()
        for m in game.state.sub(Supply).markets:
            if m.turn == turn:
                out[turn // MONTHS_PER_YEAR + 1][m.product] += m.revenue_cents
        imp = game.state.sub(Imports).month
        seized["cocaine_bought"] += imp.lots_bought
        seized["cocaine_lost"] += imp.lots_lost
        lg = game.state.sub(Logistics)
        for r in lg.results:
            if r.resolved_turn == turn and r.product == "methamphetamine":
                seized["meth_named"] += r.lots
                seized["meth_named_lost"] += r.lost_lots
        meth, _cost = lg.month.shipped("methamphetamine")
        seized["meth_shipped"] += meth
    for r in game.state.sub(Imports).results:
        seized["cocaine_resolved"] += r.lots
        seized["cocaine_arrived"] += r.arrived_lots
    return dict(out), dict(seized)


def reference_data() -> GameData:
    """Measured with the agency disabled (`agency.enabled: false`), as PL-M3c's and PL-M7a's
    references are: these targets calibrate revenue by product, and the agency raids the sites.
    Rivals trade and share demand as in play."""
    from tests.support import agency_disabled

    return agency_disabled(game_data())


def main(seeds: range = range(1, 11)) -> None:
    data = reference_data()
    w = sys.stdout.write
    w("| seed | year | " + " | ".join(PRODUCTS) + " | largest |\n")
    w("|---|---|" + "---|" * len(PRODUCTS) + "---|\n")
    for seed in seeds:
        years, seized = revenue_by_year(data, seed)
        for year in sorted(years):
            row = years[year]
            top = max(row, key=lambda k: row[k]) if any(row.values()) else "-"
            vals = " | ".join(str(row[p] // 100) for p in PRODUCTS)
            w(f"| {seed} | {year} | {vals} | {top} |\n")
        w(f"| {seed} | seizures | {seized} |\n")


if __name__ == "__main__":
    args = sys.argv[1:]
    main(range(1, int(args[0]) + 1) if args else range(1, 11))
