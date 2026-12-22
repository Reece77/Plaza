"""PL-M7c sub-task 13: the imports reference player, for the calibration targets (brief
question 12).

PL-M3c's logistics reference player (`tests.logistics_reference`), which also:

- each month buys the cheapest cocaine offer, delivered to the plaza with the lowest toll
  among those its lots can move on from (Mazatlán, whose lots join the home stock, or a
  crossing one of its open routes passes), when the dirty cash at home covers the toll and the
  money already owed (the lots are paid for from their own sales, after they arrive);
- runs cash home on every open route (PL-M3c's reference keeps two routes cargo-only, which
  leaves cocaine's takings away from home, where the producers cannot be paid from them);
- hires no one while it owes its members pay, while a producer's bill is overdue, or while
  saving for a lab that is due;
- from January 2007 runs a heroin small lab in its home plaza (held, in the producing region),
  worked by a crew of two, trying each month until it can pay the setup;
- from January 2013 runs a fentanyl small lab in its home plaza, worked by a crew of two, on
  the same terms.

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
from plaza.sim.books_state import Books
from plaza.sim.data_models import GameData
from plaza.sim.imports import lane_terms
from plaza.sim.imports_actions import BuyImport
from plaza.sim.imports_state import Imports
from plaza.sim.logistics_actions import SetRouteCash
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import active_units
from plaza.sim.supply import tier_of
from plaza.sim.supply_actions import AssignSiteCrew, OpenSite
from plaza.sim.supply_state import Supply
from tests.logistics_reference import HOME, TARGET, ReferenceGame

HEROIN_TURN = 12  # tunable-exempt: January 2007
FENTANYL_TURN = 84  # tunable-exempt: January 2013
YEARS = 11  # tunable-exempt: 2006-2016
MONTHS_PER_YEAR = 12  # tunable-exempt: the calendar
PRODUCTS = ("cannabis", "methamphetamine", "fentanyl", "heroin", "cocaine")


class ImportsGame(ReferenceGame):
    """The logistics reference player with imports and the two new labs."""

    def __init__(self, data: GameData, seed: int) -> None:
        super().__init__(data, seed)
        for route in self.state.sub(Logistics).routes:  # cash runs on every open route
            self.state = self._try(self.state, SetRouteCash(route.route_id, True))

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
        made = {s.product for s in state.sub(Supply).sites}
        due = (state.turn >= HEROIN_TURN and "heroin" not in made) or (
            state.turn >= FENTANYL_TURN and "fentanyl" not in made
        )
        reserve = tier_of(data, "small_lab").setup_cents if due else 0  # a due lab's setup
        product = data.products.product(data.balance.imports.product)
        assert product is not None
        # only where its lots can move on: a producing-region plaza (the home stock) or a
        # plaza an open route passes
        passed = {
            k
            for r in state.sub(Logistics).routes
            for k in data.catalogue.route(r.route_id).path[1:]  # type: ignore[union-attr]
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
                if toll + owed + reserve > dirty:
                    continue
                bought = self._try(state, BuyImport(offer.producer_id, lane_key, plaza_id))
                if bought is not state:
                    return bought
        return state

    def _hold_hiring(self, state: CoreState) -> None:
        """No new hires while pay is owed, a producer's bill is overdue or a lab that is due is
        not yet open:
        payroll would take the cash for them (PL-M3c's reference hires toward its headcount
        whatever its cash)."""
        overdue = any(p.due_turn < state.turn for p in state.sub(Imports).payables)
        made = {s.product for s in state.sub(Supply).sites}
        saving = (state.turn >= HEROIN_TURN and "heroin" not in made) or (
            state.turn >= FENTANYL_TURN and "fentanyl" not in made
        )
        unpaid = state.sub(Books).pay_owed_cents > 0  # members' pay missed and still owed
        headcount = len(state.sub(Members).active_ids(PLAYER_ORG_ID))
        self.target = min(TARGET, headcount) if overdue or saving or unpaid else TARGET

    def month(self) -> TurnResult:
        self._hold_hiring(self.state)
        # each lab from its month, tried again each month until the dirty cash covers its setup
        made = {s.product for s in self.state.sub(Supply).sites}
        if self.state.turn >= HEROIN_TURN and "heroin" not in made:
            self.state = self._lab(self.state, "heroin", "sierra_opium_era", "Heroin lab")
        if self.state.turn >= FENTANYL_TURN and "fentanyl" not in made:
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
    """Measured with the agency and conflict disabled (`agency.enabled`, `conflict.enabled`:
    false), as PL-M3c's and PL-M7a's references run without the agency and PL-M4's books play
    without wars: these targets calibrate revenue by product, and raids or a war that takes the
    home plaza would measure those systems instead. Rivals trade and share demand as in play."""
    from tests.support import agency_disabled, conflict_disabled

    return conflict_disabled(agency_disabled(game_data()))


def displacement(years: dict[int, dict[str, int]]) -> str:
    """The calibration's second target (Decisions made 10): fentanyl's revenue over heroin's,
    in 2013 (year 8) and over 2014-2016 (years 9-11), on a seed where fentanyl opens."""
    if not any(years.get(y, {}).get("fentanyl", 0) for y in range(8, 12)):
        return "fentanyl never opens"
    if any(y not in years for y in range(8, 12)):
        return "the game ended before 2016"  # from PL-M5b, a leader captured with no successor
    f13, h13 = years[8]["fentanyl"], years[8]["heroin"]
    f = sum(years[y]["fentanyl"] for y in (9, 10, 11))
    h = sum(years[y]["heroin"] for y in (9, 10, 11))
    if not h13:
        return "no heroin sold in 2013: miss"
    before, after = f13 / h13, (f / h if h else float("inf"))
    return f"2013 {before:.2f}, 2014-2016 {after:.2f}: {'rises' if after > before else 'miss'}"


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
        w(f"| {seed} | fentanyl to heroin | {displacement(years)} |\n")


if __name__ == "__main__":
    args = sys.argv[1:]
    # `N` runs seeds 1 to N; `A B` runs seeds A to B
    first = int(args[0]) if len(args) > 1 else 1
    last = int(args[-1]) if args else 10
    main(range(first, last + 1))
