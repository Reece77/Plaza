"""PL-M9c: the reference players of earlier milestones, rebuilt on the budget planner.

Each keeps the moves its milestone gave it; the planner decides only whether it can afford a
move that costs money. With unlimited cash every player here makes the moves it made before.

| Player | From | Its moves |
| --- | --- | --- |
| `Idle` | PL-M5b's cautious | none |
| `Passive` | PL-M7b's passive | crews of two hold the free plazas next to home |
| `Growth` | PL-M3a.1's load | recruits couriers to its headcount; a crew of six claims a plaza each January |
| `LogisticsPlayer` | PL-M3c's reference | `Growth` to 90, three sites, four routes, cargo spread |
| `AgencyAggressive` | PL-M5b's aggressive | `Logistics` with heavy tax in every held plaza each January |
| `Warlord7b` | PL-M7b's warlord | `AgencyAggressive` with an all-out war from 2007 and its truce rule |
| `ImportsPlayer` | PL-M7c's imports player | `Logistics` with cash runs on every route, heroin and fentanyl labs and cocaine imports |

`Imports` lost its own spending rules (no hiring while pay is owed, a bill is overdue or a
lab is due; a due lab's setup kept back from buying): the planner's tiers do that work.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import ClassVar, Final

from simcore.org.models import OrgState

from plaza.balance.game import Game
from plaza.balance.planner import Budget, Policy, Shed, Want, plan, position_of
from plaza.sim.actions import Action, MakeOffer, Meet, OpenSearch, WithdrawOffer
from plaza.sim.books_actions import Borrow, SetLaundering
from plaza.sim.books_state import Books
from plaza.sim.conflict_actions import ProposeTruce, SetWarIntensity, SetWarSpending
from plaza.sim.conflict_state import Conflict, War
from plaza.sim.conflict_views import player_cost
from plaza.sim.heat import band_of
from plaza.sim.heat_state import Heat
from plaza.sim.imports import lane_terms
from plaza.sim.imports_actions import BuyImport
from plaza.sim.imports_state import Imports as ImportsState
from plaza.sim.imports_state import Offer
from plaza.sim.logistics_actions import OpenRouteAction, SetRouteCash, SetRouteLoad
from plaza.sim.logistics_state import Logistics as LogisticsState
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.recruitment import Recruitment
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import active_units
from plaza.sim.supply import available, slot_accepts, tier_of
from plaza.sim.supply_actions import AssignSiteCrew, OpenSite, SetSitePlan
from plaza.sim.supply_state import Supplier, Supply
from plaza.sim.supply_views import explain_margin
from plaza.sim.territory import neighbour_ids
from plaza.sim.territory_actions import AssignUnit, SetPlazaSpending, SetTaxLevel
from plaza.sim.territory_state import Territory

MONTHS_PER_YEAR: Final = 12  # tunable-exempt: the calendar
INSTRUMENT_POLICY: Final = Policy(buffer_months=2, reserve_months=3)  # tunable-exempt (brief Q2)

type Move = tuple[Want, Callable[[], None]]


class Planned(Game):
    """A player that spends through the planner. Subclasses add `wants` (in their order of
    preference, each with the move that spends it), `reserves` (planned one-offs not yet due)
    and free moves in `prepare` (before the wants) and `moves` (after)."""

    policy: ClassVar[Policy] = INSTRUMENT_POLICY
    manages_production: ClassVar[bool] = True
    borrows: ClassVar[bool] = True
    PLAN_STEP: ClassVar[int] = 25  # tunable-exempt: points of a site's plan moved a month
    budget: Budget | None = None

    def prepare(self) -> None:
        """Free moves before the month's spending (a search opened, a tax level set)."""

    def wants(self) -> list[Move]:
        return []

    def reserves(self) -> tuple[Want, ...]:
        return ()

    def moves(self) -> None:
        """Free moves after the month's spending (a crew formed, a claim made)."""

    def before_turn(self) -> None:
        super().before_turn()
        self.prepare()
        wants = self.wants()
        position = position_of(self.state, self.balances, self.data)
        budget = plan(position, tuple(w for w, _ in wants), self.policy, self.reserves())
        self.budget = budget
        self.shed(budget.shed)
        if budget.shed and self.borrows:
            self.borrow(budget)
        if self.manages_production:
            self.suppliers()
            self.production(budget)
        for want, run in wants:
            if budget.grants(want.key):
                run()
        self.moves()

    MARGIN_MONTHS: ClassVar[int] = 3  # tunable-exempt: months of margins a decision reads

    def margins(self) -> dict[str, int]:
        """Each traded product's margin a lot last month before running costs (running costs
        are paid whatever the plan), from the Markets screen's Explain: price less supply less
        haul and tolls a lot. The first market that sold it."""
        out: dict[str, int] = {}
        for m in self.state.sub(Supply).markets:
            if m.product in out or m.turn != self.state.turn - 1 or m.sold_lots == 0:
                continue
            market = next(x for x in self.data.markets.markets if x.id == m.market_id)
            ex = explain_margin(self.state, self.data, market.key, m.product)
            running = next(ln.value for ln in ex.lines if ln.label == "Running cost a lot")
            out[m.product] = ex.total + running
        return out

    def production(self, budget: Budget) -> None:
        """Run each site at the plan its product earns: a product whose margin before running
        costs averaged below zero over the last `MARGIN_MONTHS` months it sold has its sites'
        plan lowered a step; one that averaged above zero has it raised a step."""
        del budget
        history = self.__dict__.setdefault("_margins", {})
        for product, margin in self.margins().items():
            history[product] = [*history.get(product, [])[-(self.MARGIN_MONTHS - 1) :], margin]
        for site in sorted(self.state.sub(Supply).sites, key=lambda x: x.id):
            seen = history.get(site.product, [])
            if len(seen) < self.MARGIN_MONTHS:
                continue
            mean = sum(seen) // len(seen)
            if mean < 0:
                plan = max(self.PLAN_STEP, site.plan_pct - self.PLAN_STEP)
            elif mean > 0:
                plan = min(100, site.plan_pct + self.PLAN_STEP)
            else:
                continue
            if plan != site.plan_pct:
                self.attempt(SetSitePlan(site.id, plan))

    GOOD_RECORD_BP: ClassVar[int] = 8_000  # tunable-exempt: a supplier kept while it delivers
    UNTRIED_BP: ClassVar[int] = 8_000  # tunable-exempt: what an untried supplier is taken for
    TRIAL_MONTHS: ClassVar[int] = 3  # tunable-exempt: months ordered before a record counts

    def _record_bp(self, sup: Supplier) -> int:
        """A supplier's shown record: the share of what was ordered that arrived."""
        if sup.months_ordered < self.TRIAL_MONTHS or not sup.units_ordered:
            return self.UNTRIED_BP
        return sup.units_delivered * 10_000 // sup.units_ordered

    def suppliers(self) -> None:
        """Keep a supplier while its shown record (Supply chain: delivered of ordered) is good;
        otherwise move the slot to the trading supplier with the best record, untried ones taken
        as fair, the cheaper first on a tie."""
        supply = self.state.sub(Supply)
        turn = self.state.turn
        for site in sorted(supply.sites, key=lambda x: x.id):
            changes: list[tuple[str, int]] = []
            for slot, current_id in site.suppliers:
                current = next((x for x in supply.suppliers if x.id == current_id), None)
                if current is None or self._record_bp(current) >= self.GOOD_RECORD_BP:
                    continue
                nodes = slot_accepts(self.data, site.family, slot)
                others = [
                    x
                    for x in supply.suppliers
                    if x.node in nodes and available(x, turn) and x.id != current_id
                ]
                best = max(
                    others, key=lambda x: (self._record_bp(x), -x.price_bp, -x.id), default=None
                )
                if best is not None and self._record_bp(best) > self._record_bp(current):
                    changes.append((slot, best.id))
            if changes:
                self.attempt(SetSitePlan(site.id, site.plan_pct, None, tuple(changes)))

    def borrow(self, budget: Budget) -> None:
        """Cash at home short of pay and bills: borrow the shortfall and the buffer from the
        financier with the lowest shown rate that will lend, one loan at a time."""
        books = self.state.sub(Books)
        if any(loan.status == "open" for loan in books.loans):
            return  # one loan at a time
        from plaza.sim.books import cash

        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        need = budget.pay + budget.bills + budget.buffer - dirty
        if need <= 0:
            return
        need = -(-need // 100_000) * 100_000  # whole thousands of dollars
        for f in sorted(books.financiers, key=lambda x: (x.rate_bp, x.id)):
            owed = sum(ln.outstanding_cents for ln in books.loans if ln.financier_id == f.id and ln.status == "open")
            room = f.limit_cents - owed
            if room <= 0:
                continue
            if self.attempt(Borrow(f.id, min(room, need))):
                return

    def shed(self, cuts: tuple[Shed, ...]) -> None:
        """Give up spending in the planner's order (only what this player has set)."""
        for cut in cuts:
            if cut == "war_spending":
                for war in self.state.sub(Conflict).wars:
                    side = war.side_of(PLAYER_ORG_ID)
                    if war.active and side is not None and war.spending(side):
                        self.attempt(SetWarSpending(war.id, 0))
            elif cut == "plaza_spending":
                for hold in self.state.sub(Territory).holds:
                    if hold.upkeep_cents or hold.patronage_cents:
                        self.attempt(SetPlazaSpending(hold.plaza_id, 0, 0))
            elif cut == "laundering":
                for front in self.state.sub(Books).fronts:
                    if front.planned_cents:
                        self.attempt(SetLaundering(front.id, 0))
            elif cut == "offers":
                for offer in self.state.sub(Recruitment).offers:
                    if offer.status == "pending" and offer.entity_id == PLAYER_ORG_ID:
                        self.attempt(WithdrawOffer(offer.id))


class Idle(Planned):
    """PL-M5b's cautious player: no action (the start field and the start route only)."""

    manages_production = False
    borrows = False


class Passive(Planned):
    """PL-M7b's passive player: at New game, crews of `PASSIVE_CREW` hold the free plazas next
    to home; it recruits nobody and spends nothing."""

    PASSIVE_CREW: ClassVar[int] = 2  # tunable-exempt: starting members in each crew
    manages_production = False
    borrows = False

    def setup(self) -> None:
        state, data = self.state, self.data
        terr = state.sub(Territory)
        rivals = state.sub(Rivals)
        rival_plazas = {h.plaza_id for r in rivals.active() for h in r.holdings}
        free = [
            p
            for p in sorted(neighbour_ids(data, terr.home_plaza_id))
            if terr.hold(p) is None and p not in rival_plazas
        ]
        crew = [p for p in state.sub(Members).active_ids(PLAYER_ORG_ID) if p != LEADER_ID]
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


class Growth(Planned):
    """PL-M3a.1's load, through the planner: one recruitment search kept open (vouched
    couriers in the home plaza's zone); each open recruit met and offered their ask while
    members and pending offers stay under `target`, as the budget allows; each January from the
    second year a crew of the `CREW` newest root members claims the lowest-id free plaza next to
    one held."""

    target: int = 60  # tunable-exempt: decision 18's headcount
    CREW: ClassVar[int] = 6  # tunable-exempt
    FIRST_CREW_TURN: ClassVar[int] = 12  # tunable-exempt: January of the second year

    def _home_zone(self) -> str:
        home = self.state.sub(Territory).home_plaza_id
        return next(p.zone for p in self.data.plazas.plazas if p.id == home)

    def prepare(self) -> None:
        super().prepare()
        if not any(s.status == "open" for s in self.state.sub(Recruitment).searches):
            self.attempt(OpenSearch(LEADER_ID, self._home_zone(), "courier", "vouched"))

    def wants(self) -> list[Move]:
        return [*super().wants(), *self.hires()]

    def hires(self) -> list[Move]:
        rec = self.state.sub(Recruitment)
        count = len(self.state.sub(Members).active_ids(PLAYER_ORG_ID))
        pending = {o.candidate_id for o in rec.offers if o.status == "pending"}
        out: list[Move] = []
        for c in rec.candidates:
            if c.status != "open" or c.person_id in pending:
                continue
            if count + len(pending) + len(out) >= self.target:
                break
            monthly = math.ceil(c.ask_cents / MONTHS_PER_YEAR)
            out.append((Want(f"hire:{c.person_id}", 0, monthly), self._hire(c.person_id, monthly)))
        return out

    def _hire(self, person_id: int, monthly: int) -> Callable[[], None]:
        def run() -> None:
            rec = self.state.sub(Recruitment)
            cand = next((c for c in rec.candidates if c.person_id == person_id), None)
            if cand is None or cand.status != "open":
                return
            if cand.interviewed_turn is None:
                self.attempt(Meet(person_id))
            self.attempt(MakeOffer(person_id, monthly))

        return run

    def moves(self) -> None:
        super().moves()
        if self.state.turn >= self.FIRST_CREW_TURN and self.state.turn % MONTHS_PER_YEAR == 0:
            self.crew_claim()

    def _claim_target(self) -> int | None:
        terr = self.state.sub(Territory)
        taken = {h.plaza_id for h in terr.holds}
        taken |= {h.plaza_id for r in self.state.sub(Rivals).active() for h in r.holdings}
        near = {n for p in terr.held_ids() for n in neighbour_ids(self.data, p)}
        free = sorted(near - taken)
        return free[0] if free else None

    def root_free(self) -> list[int]:
        """Members directly under the leader in no unit, oldest first."""
        in_unit = {m.person_id for m in self.state.sub(OrgState).members}
        return [
            pid
            for pid in self.state.sub(Members).active_ids(PLAYER_ORG_ID)
            if pid != LEADER_ID and pid not in in_unit
        ]

    def crew_claim(self) -> None:
        root = self.root_free()
        if len(root) < self.CREW:
            return
        target = self._claim_target()
        if target is None:
            return
        unit_id = self.state.sub(OrgState).next_unit_id
        if not self.attempt(CreateUnit("crew", f"Crew {unit_id}")):
            return
        for pid in sorted(root, reverse=True)[: self.CREW]:
            self.attempt(MoveMember(pid, unit_id))
        self.attempt(AssignUnit(unit_id, target))


HOME: Final = 4  # tunable-exempt: the home plaza at New game (Culiacán)
SHARE: Final = 10  # tunable-exempt: the logistics player's load a product on each truck route

LOGISTICS_START: Final[tuple[Action, ...]] = (
    OpenSite(HOME, "field", "makeshift", "cannabis", "greenhouse_cultivation"),
    OpenSite(HOME, "small_lab", "small_lab", "methamphetamine", "ephedrine_era"),
    CreateUnit("crew", "Growers"),  # unit 1
    CreateUnit("crew", "Lab"),  # unit 2
    MoveMember(8, 1),
    MoveMember(9, 1),
    MoveMember(3, 2),
    MoveMember(4, 2),
    AssignSiteCrew(2, 1),
    AssignSiteCrew(3, 2),
    OpenRouteAction(3),
    OpenRouteAction(5),
    OpenRouteAction(8),
    SetRouteCash(3, False),
    SetRouteCash(5, False),
    # spread the cargo: each truck route takes at most SHARE lots of a product a month, and the
    # air route takes the rest (routes run in id order: 1, 3, 5, then 8)
    *(SetRouteLoad(r, p, SHARE) for r in (1, 3, 5) for p in ("cannabis", "methamphetamine")),
)


class LogisticsPlayer(Growth):
    """PL-M3c's reference: `Growth` recruiting to 90, with the start actions above (two sites
    in the home plaza with crews of two, three more routes, cargo spread). The two sites' setup
    is paid at New game, as before."""

    target = 90  # tunable-exempt: past stage 3

    def setup(self) -> None:
        super().setup()
        for action in LOGISTICS_START:
            self.state = self._try(self.state, action)


class AgencyAggressive(LogisticsPlayer):
    """PL-M5b's aggressive player: `Logistics`, with heavy tax in every held plaza each
    January."""

    def prepare(self) -> None:
        if self.state.turn % MONTHS_PER_YEAR == 0:
            for hold in self.state.sub(Territory).holds:
                if hold.held:
                    self.attempt(SetTaxLevel(hold.plaza_id, "heavy"))
        super().prepare()


class Warlord7b(AgencyAggressive):
    """PL-M7b's warlord: `AgencyAggressive`, sending a crew of `WAR_CREW` root members to war
    with a rival holding a plaza next to one it holds, from January 2007, at all-out. Each
    month at war it proposes a truce when its cash is under `CASH_MONTHS` of the war's cost or
    its heat is severe. Its war is not a planner want: it opens it as before, and the truce rule
    is its exit (PL-M9c decisions)."""

    WAR_CREW: ClassVar[int] = 6  # tunable-exempt: the load player's crew
    WAR_TURN: ClassVar[int] = 12  # tunable-exempt: January of year 2
    CASH_MONTHS: ClassVar[int] = 3  # tunable-exempt: the truce line, months of the war's cost
    SEVERE: ClassVar[int] = 3  # tunable-exempt: heat band index of "severe"
    INTENSITY: ClassVar[str] = "all_out"  # tunable-exempt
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

    def war_target(self) -> int | None:
        terr = self.state.sub(Territory)
        rivals = self.state.sub(Rivals)
        near = sorted({n for p in terr.held_ids() for n in neighbour_ids(self.data, p)})
        return next((p for p in near if rivals.holder_of(p) is not None), None)

    def open_war(self) -> None:
        ready = self.form_crew()
        if ready is None:
            return
        unit_id, target = ready
        before = {w.id for w in self.state.sub(Conflict).wars}
        if not self.attempt(AssignUnit(unit_id, target)):
            return
        new = [w for w in self.state.sub(Conflict).wars if w.id not in before]
        if new:
            self.war_id = new[0].id
            self.attempt(SetWarIntensity(new[0].id, self.INTENSITY))

    def form_crew(self) -> tuple[int, int] | None:
        """The war crew of `WAR_CREW` root members, formed but not yet sent, and its target:
        (unit id, plaza id); None while no rival holds a plaza next to one it holds."""
        target = self.war_target()
        if target is None:
            return None
        root = self.root_free()
        if len(root) < self.WAR_CREW:
            return None
        unit_id = self.state.sub(OrgState).next_unit_id
        if not self.attempt(CreateUnit("crew", "War crew")):
            return None
        for pid in sorted(root, reverse=True)[: self.WAR_CREW]:
            self.attempt(MoveMember(pid, unit_id))
        return unit_id, target

    def truce_rule(self, war: War) -> bool:
        from plaza.sim.books import cash

        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        cost = player_cost(self.state, self.data, war)
        short = cost > 0 and dirty < self.CASH_MONTHS * cost
        heat = band_of(self.data.balance.heat, self.state.sub(Heat).org_bp) >= self.SEVERE
        return short or heat


class ImportsPlayer(LogisticsPlayer):
    """PL-M7c's imports player: `Logistics` with cash runs on every open route, a heroin small
    lab from January 2007 and a fentanyl one from January 2013 (each crewed by the two newest
    members), and each month the cheapest cocaine offer bought to the delivery plaza with the
    lowest toll where its lots can move on (a producing-region plaza, or a plaza an open route
    passes). At most one purchase a month."""

    _bought: bool = False
    HEROIN_TURN: ClassVar[int] = 12  # tunable-exempt: January 2007
    FENTANYL_TURN: ClassVar[int] = 84  # tunable-exempt: January 2013
    LABS: ClassVar[tuple[tuple[str, str, str, int], ...]] = (
        ("heroin", "sierra_opium_era", "Heroin lab", 12),
        ("fentanyl", "synthetic_opioid_era", "Fentanyl lab", 84),
    )  # tunable-exempt: (product, family, crew name, from turn)

    def setup(self) -> None:
        super().setup()
        for route in self.state.sub(LogisticsState).routes:  # cash runs on every open route
            self.state = self._try(self.state, SetRouteCash(route.route_id, True))

    # --- labs -----------------------------------------------------------------------------

    def _made(self) -> set[str]:
        return {s.product for s in self.state.sub(Supply).sites}

    def _lab_want(self, product: str) -> Want:
        tier = tier_of(self.data, "small_lab")
        return Want(f"lab:{product}", tier.setup_cents, tier.running_cents)

    def reserves(self) -> tuple[Want, ...]:
        made, turn, ahead = self._made(), self.state.turn, self.policy.reserve_months
        return (
            *super().reserves(),
            *(
                self._lab_want(product)
                for product, _family, _name, start in self.LABS
                if product not in made and turn < start <= turn + ahead
            ),
        )

    def lab_moves(self) -> list[Move]:
        made, turn = self._made(), self.state.turn
        return [
            (self._lab_want(product), self._open_lab(product, family, name))
            for product, family, name, start in self.LABS
            if turn >= start and product not in made
        ]

    def _open_lab(self, product: str, family: str, name: str) -> Callable[[], None]:
        def run() -> None:
            before = {s.id for s in self.state.sub(Supply).sites}
            if not self.attempt(OpenSite(HOME, "small_lab", "small_lab", product, family)):
                return
            new = [s.id for s in self.state.sub(Supply).sites if s.id not in before]
            if not new or not self.attempt(CreateUnit("crew", name)):
                return
            unit = max(u.id for u in active_units(self.state))
            newest = sorted(self.state.sub(Members).active_ids(PLAYER_ORG_ID))[-2:]
            for pid in newest:
                self.attempt(MoveMember(pid, unit))
            self.attempt(AssignSiteCrew(new[0], unit))

        return run

    # --- imports --------------------------------------------------------------------------

    def _choices(self) -> list[tuple[int, int, str, int]]:
        """(toll bp, transit months, lane key, plaza id) for every delivery plaza where lots
        can move on, cheapest first."""
        data, state = self.data, self.state
        passed = {
            k
            for r in state.sub(LogisticsState).routes
            for k in data.routes.route(r.route_id).path[1:]  # type: ignore[union-attr]
        }
        choices = []
        for lane in data.routes.import_lanes:
            for key in lane.plazas:
                plaza = data.plazas.plaza(key)
                assert plaza is not None
                if plaza.zone != "producing_region" and key not in passed:
                    continue
                terms = lane_terms(state, data, lane, key)
                choices.append((self.lane_rank(terms.toll_bp, plaza.kind), terms.transit_months, lane.key, plaza.id))
        return sorted(choices)

    def lane_rank(self, toll_bp: int, plaza_kind: str) -> int:
        """How the player ranks a delivery plaza: by its toll."""
        del plaza_kind
        return toll_bp

    def import_moves(self) -> list[Move]:
        imp = self.state.sub(ImportsState)
        offers = sorted((o for o in imp.offers if o.turn == self.state.turn), key=lambda o: o.price_cents)
        product = self.data.products.product(self.data.balance.imports.product)
        assert product is not None
        choices = self._choices()
        if not choices:
            return []
        self._bought = False
        out: list[Move] = []
        for i, offer in enumerate(offers):
            # the toll is paid when the lots leave, and the bill once they arrive: the player
            # keeps both in hand before it buys
            toll_bp = min(self._toll_bp(c) for c in choices)
            toll = toll_bp * offer.lots * product.ref_price_cents // 10_000
            bill = offer.lots * offer.price_cents
            out.append((Want(f"import:{i}", toll + bill, 0), self._buy(offer, choices)))
        return out

    def _toll_bp(self, choice: tuple[int, int, str, int]) -> int:
        lane = next(ln for ln in self.data.routes.import_lanes if ln.key == choice[2])
        plaza = next(p for p in self.data.plazas.plazas if p.id == choice[3])
        return lane_terms(self.state, self.data, lane, plaza.key).toll_bp

    def _buy(self, offer: Offer, choices: list[tuple[int, int, str, int]]) -> Callable[[], None]:
        def run() -> None:
            if self._bought:
                return
            for _rank, _months, lane_key, plaza_id in choices:
                if self.attempt(BuyImport(offer.producer_id, lane_key, plaza_id)):
                    self._bought = True
                    return

        return run

    def wants(self) -> list[Move]:
        return [*self.lab_moves(), *self.import_moves(), *super().wants()]

