"""PL-M9c: the earlier milestones' reference players as they were, frozen as their guards'
instruments (Reece, 2026-12-12: PL-M9c decisions 2 and 4).

They do not spend through the planner: each guard keeps the player it was calibrated on, so
its reading here equals its reading on main. The originals stay in `tests/*_reference.py`;
`tests/unit/test_balance.py` shows each port plays the same game as its original.

- `FrozenIdle` (PL-M5b's cautious, `tests.agency_reference.CautiousGame`): no action.
- `FrozenPassive` (PL-M7b's passive, `tests.rivals_reference.PassiveGame`).
- `FrozenLogistics` (PL-M3c's reference, `tests.logistics_reference.ReferenceGame`): PL-M3a.1's
  load recruiting to 90 with no budget, each January's crew claim, and `LOGISTICS_START`.
- `FrozenAggressive` (PL-M5b's aggressive, `tests.agency_reference.AggressiveGame`):
  `FrozenLogistics` with heavy tax in every held plaza each January.
- `FrozenWarlord` (PL-M7b's warlord, `tests.rivals_reference.WarlordGame`).
- `FrozenImports` (PL-M7c's imports player, `tests.imports_reference.ImportsGame`).
- `FrozenCut`, `FrozenNoCut`, `FrozenHeavyCut` (PL-M7d's quality reading,
  `tests.quality_reference.sales_by_year`): `FrozenImports` with every cut set each month.
"""

from __future__ import annotations

import math
from typing import ClassVar, Final

from simcore.org.models import OrgState

from plaza.balance.game import Game
from plaza.balance.players import HOME, LOGISTICS_START, MONTHS_PER_YEAR, set_tax, war_crew
from plaza.sim.actions import MakeOffer, Meet, OpenSearch
from plaza.sim.books import cash
from plaza.sim.books_state import Books
from plaza.sim.conflict_actions import ProposeTruce, SetWarIntensity
from plaza.sim.conflict_state import Conflict, War
from plaza.sim.conflict_views import player_cost
from plaza.sim.heat import band_of
from plaza.sim.heat_state import Heat
from plaza.sim.imports import lane_terms
from plaza.sim.imports_actions import BuyImport
from plaza.sim.imports_state import Imports
from plaza.sim.logistics_actions import SetRouteCash
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.quality_data import CutLevel
from plaza.sim.recruitment import Recruitment
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import active_units
from plaza.sim.supply import tier_of
from plaza.sim.supply_actions import AssignSiteCrew, CloseSite, OpenSite, SetCut
from plaza.sim.supply_state import Supply
from plaza.sim.territory import neighbour_ids
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory

TARGET: Final = 90  # tunable-exempt: PL-M3c's headcount


class FrozenIdle(Game):
    """PL-M5b's cautious player: no action (the start field and the start route only)."""


class FrozenPassive(Game):
    """PL-M7b's passive player: at New game, crews of `PASSIVE_CREW` hold the free plazas
    next to home; nothing after."""

    PASSIVE_CREW: ClassVar[int] = 2  # tunable-exempt: starting members in each crew

    def setup(self) -> None:
        super().setup()
        terr = self.state.sub(Territory)
        rival_plazas = {h.plaza_id for r in self.state.sub(Rivals).active() for h in r.holdings}
        free = [
            p
            for p in sorted(neighbour_ids(self.data, terr.home_plaza_id))
            if terr.hold(p) is None and p not in rival_plazas
        ]
        crew = [p for p in self.state.sub(Members).active_ids(PLAYER_ORG_ID) if p != LEADER_ID]
        for plaza in free:
            if len(crew) < self.PASSIVE_CREW:
                break
            unit_id = self.state.sub(OrgState).next_unit_id
            if not self.attempt(CreateUnit("crew", f"Crew {unit_id}")):
                break
            for pid in crew[: self.PASSIVE_CREW]:
                self.attempt(MoveMember(pid, unit_id))
            crew = crew[self.PASSIVE_CREW :]
            self.attempt(AssignUnit(unit_id, plaza))


class FrozenLogistics(Game):
    """PL-M3c's logistics reference player: PL-M3a.1's load recruiting to `target` with no
    budget (it hires while it owes pay, the PL-M5b defect the planner fixes for the other
    players), each January's crew claim from the second year, and `LOGISTICS_START`."""

    CREW: ClassVar[int] = 6  # tunable-exempt: PL-M3a.1's crew
    FIRST_CREW_TURN: ClassVar[int] = 12  # tunable-exempt: January of the second year
    target: int = TARGET

    def setup(self) -> None:
        super().setup()
        for action in LOGISTICS_START:
            self.state = self._try(self.state, action)

    def before_turn(self) -> None:
        super().before_turn()
        self._recruit()
        if self.state.turn >= self.FIRST_CREW_TURN and self.state.turn % MONTHS_PER_YEAR == 0:
            self._crew()

    def _recruit(self) -> None:
        state = self.state
        count = len(state.sub(Members).active_ids(PLAYER_ORG_ID))
        if not any(s.status == "open" for s in state.sub(Recruitment).searches):
            home = state.sub(Territory).home_plaza_id
            zone = next(p.zone for p in self.data.plazas.plazas if p.id == home)
            self.attempt(OpenSearch(LEADER_ID, zone, "courier", "vouched"))
        rec = self.state.sub(Recruitment)
        pending = {o.candidate_id for o in rec.offers if o.status == "pending"}
        for c in rec.candidates:
            if c.status != "open" or c.person_id in pending:
                continue
            if count + len(pending) >= self.target:
                break
            if c.interviewed_turn is None:
                self.attempt(Meet(c.person_id))
            before = len(self.state.sub(Recruitment).offers)
            self.attempt(MakeOffer(c.person_id, math.ceil(c.ask_cents / MONTHS_PER_YEAR)))
            if len(self.state.sub(Recruitment).offers) > before:
                pending.add(c.person_id)

    def root_free(self) -> list[int]:
        in_unit = {m.person_id for m in self.state.sub(OrgState).members}
        return [
            pid
            for pid in self.state.sub(Members).active_ids(PLAYER_ORG_ID)
            if pid != LEADER_ID and pid not in in_unit
        ]

    def _crew(self) -> None:
        root = self.root_free()
        if len(root) < self.CREW:
            return
        terr = self.state.sub(Territory)
        taken = {h.plaza_id for h in terr.holds}
        taken |= {h.plaza_id for r in self.state.sub(Rivals).active() for h in r.holdings}
        near = {n for p in terr.held_ids() for n in neighbour_ids(self.data, p)}
        free = sorted(near - taken)
        if not free:
            return
        unit_id = self.state.sub(OrgState).next_unit_id
        self.attempt(CreateUnit("crew", f"Crew {unit_id}"))
        for pid in sorted(root, reverse=True)[: self.CREW]:
            self.attempt(MoveMember(pid, unit_id))
        self.attempt(AssignUnit(unit_id, free[0]))


class FrozenAggressive(FrozenLogistics):
    """PL-M5b's aggressive player: heavy tax in every held plaza each January, before the
    month's recruiting."""

    def before_turn(self) -> None:
        if self.state.turn % MONTHS_PER_YEAR == 0:
            set_tax(self, "heavy")
        super().before_turn()


class ProductOnly(FrozenAggressive):
    """PL-M10 sub-task 3's reading, not a guard's instrument: `FrozenAggressive` with its two
    new sites making one product. `methamphetamine`: the greenhouse becomes a second small lab
    and the start field closes; `cannabis`: the small lab becomes a second field. Site and
    unit ids are as in `LOGISTICS_START`, so the crews go where they always went."""

    product: ClassVar[str]

    def setup(self) -> None:
        Game.setup(self)
        lab = OpenSite(HOME, "small_lab", "small_lab", "methamphetamine", "ephedrine_era")
        field = OpenSite(HOME, "field", "makeshift", "cannabis", "field_cultivation")
        for action in LOGISTICS_START:
            if isinstance(action, OpenSite) and self.product == "methamphetamine":
                action = lab
            elif isinstance(action, OpenSite):
                action = action if action.product == "cannabis" else field
            self.state = self._try(self.state, action)
        if self.product == "methamphetamine":
            self.state = self._try(self.state, CloseSite(1))


class CannabisOnly(ProductOnly):
    product: ClassVar[str] = "cannabis"


class MethOnly(ProductOnly):
    product: ClassVar[str] = "methamphetamine"


class FrozenWarlord(FrozenAggressive):
    """PL-M7b's warlord: an all-out war from January 2007 with a crew of `WAR_CREW` root
    members; each month at war it proposes a truce when its dirty cash is under `CASH_MONTHS`
    of the war's cost or its heat is severe."""

    WAR_CREW: ClassVar[int] = 6  # tunable-exempt: the load player's crew
    WAR_TURN: ClassVar[int] = 12  # tunable-exempt: January of year 2
    CASH_MONTHS: ClassVar[int] = 3  # tunable-exempt: the truce line, months of the war's cost
    SEVERE: ClassVar[int] = 3  # tunable-exempt: heat band index of "severe"
    war_id: int | None = None
    proposals: int = 0
    rule_fired_turn: int | None = None

    def before_turn(self) -> None:
        if self.war_id is None and self.state.turn >= self.WAR_TURN:
            self.open_war()
        war = self.war()
        if war is not None and war.active and war.months > 0 and self.truce_rule(war):
            if self.rule_fired_turn is None:
                self.rule_fired_turn = self.state.turn
            self.proposals += 1
            self.attempt(ProposeTruce(war.id))
        super().before_turn()

    def war(self) -> War | None:
        return None if self.war_id is None else self.state.sub(Conflict).war(self.war_id)

    def open_war(self) -> None:
        ready = war_crew(self, self.WAR_CREW)
        if ready is None:
            return
        unit_id, target = ready
        before = {w.id for w in self.state.sub(Conflict).wars}
        if not self.attempt(AssignUnit(unit_id, target)):
            return
        new = [w for w in self.state.sub(Conflict).wars if w.id not in before]
        if new:
            self.war_id = new[0].id
            self.attempt(SetWarIntensity(new[0].id, "all_out"))

    def truce_rule(self, war: War) -> bool:
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        cost = player_cost(self.state, self.data, war)
        short = cost > 0 and dirty < self.CASH_MONTHS * cost
        heat = band_of(self.data.balance.heat, self.state.sub(Heat).org_bp) >= self.SEVERE
        return short or heat


class FrozenImports(FrozenLogistics):
    """PL-M7c's imports player: cash runs on every route, a heroin small lab from January 2007
    and a fentanyl one from January 2013, the cheapest import it can afford each month, and its
    hiring holds (no hires while pay is owed, a producer's bill is overdue or a lab is due)."""

    HEROIN_TURN: ClassVar[int] = 12  # tunable-exempt: January 2007
    FENTANYL_TURN: ClassVar[int] = 84  # tunable-exempt: January 2013

    def setup(self) -> None:
        super().setup()
        for route in self.state.sub(Logistics).routes:
            self.state = self._try(self.state, SetRouteCash(route.route_id, True))

    def _due(self) -> bool:
        made = {s.product for s in self.state.sub(Supply).sites}
        turn = self.state.turn
        return (turn >= self.HEROIN_TURN and "heroin" not in made) or (
            turn >= self.FENTANYL_TURN and "fentanyl" not in made
        )

    def _lab(self, product: str, family: str, name: str) -> None:
        state = self.state
        before = {s.id for s in state.sub(Supply).sites}
        state = self._try(state, OpenSite(HOME, "small_lab", "small_lab", product, family))
        new = [s.id for s in state.sub(Supply).sites if s.id not in before]
        if new:
            state = self._try(state, CreateUnit("crew", name))
            unit = max(u.id for u in active_units(state))
            for pid in sorted(state.sub(Members).active_ids(PLAYER_ORG_ID))[-2:]:
                state = self._try(state, MoveMember(pid, unit))
            state = self._try(state, AssignSiteCrew(new[0], unit))
        self.state = state

    def _buy(self) -> None:
        state, data = self.state, self.data
        imp = state.sub(Imports)
        offers = sorted(
            (o for o in imp.offers if o.turn == state.turn), key=lambda o: o.price_cents
        )
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        owed = sum(p.cents for p in imp.payables)
        reserve = tier_of(data, "small_lab").setup_cents if self._due() else 0
        product = data.products.product(data.balance.imports.product)
        assert product is not None
        passed = set()
        for r in state.sub(Logistics).routes:
            route = data.routes.route(r.route_id)
            assert route is not None
            passed |= set(route.path[1:])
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
                    self.state = bought
                    return

    def _hold_hiring(self) -> None:
        state = self.state
        overdue = any(p.due_turn < state.turn for p in state.sub(Imports).payables)
        unpaid = state.sub(Books).pay_owed_cents > 0
        headcount = len(state.sub(Members).active_ids(PLAYER_ORG_ID))
        held = overdue or self._due() or unpaid
        self.target = min(TARGET, headcount) if held else TARGET

    def before_turn(self) -> None:
        self._hold_hiring()
        made = {s.product for s in self.state.sub(Supply).sites}
        if self.state.turn >= self.HEROIN_TURN and "heroin" not in made:
            self._lab("heroin", "sierra_opium_era", "Heroin lab")
        if self.state.turn >= self.FENTANYL_TURN and "fentanyl" not in made:
            self._lab("fentanyl", "synthetic_opioid_era", "Fentanyl lab")
        self._buy()
        super().before_turn()


class FrozenCut(FrozenImports):
    """PL-M7d's quality reading: `FrozenImports` with every cut it trades at `CUT`, set each
    month before it plays."""

    CUT: ClassVar[CutLevel] = "none"  # tunable-exempt

    def before_turn(self) -> None:
        for p in self.data.products.products:
            for m in self.data.markets.markets:
                self.attempt(SetCut(m.key, p.key, self.CUT))  # a product not yet traded refuses
        super().before_turn()


class FrozenNoCut(FrozenCut):
    CUT: ClassVar[CutLevel] = "none"  # tunable-exempt


class FrozenHeavyCut(FrozenCut):
    CUT: ClassVar[CutLevel] = "heavy"  # tunable-exempt
