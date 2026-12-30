"""PL-M9c: the five strategies PL-M10 calibrates against (spec §18; brief sub-task 4).

Each strategy plays one background, spends through the planner with its own `Policy`, names a
successor once it can afford one (brief question 5), answers truce offers by its own rule, and
leaves every event to the answers phase's default (the first choice). It reads only what the
screens show.

- `Cautious` (on `Growth`): grows to stage 2; one greenhouse beside the start field, either
  reopened if lost; the start route only; light tax; stops growing and lowers its plans while
  heat is raised or worse; a retail front laundering at plausible; no war; accepts any truce.
- `Aggressive` (on `Labs`): PL-M5b's aggressive moves (recruits to 90, three sites, four routes,
  heavy tax each January) with PL-M7c's labs; accepts any truce.
- `Launderer` (on `Cautious`): the Accountant; a front of each type it can afford in each held
  plaza, cheapest first, each laundering at plausible; each December it pays the leader the
  clean cash above the next front's price.
- `Warlord` (on `Aggressive`): goes to war from January 2007 once it holds `war_months` of an
  all-out war's cost; all-out while its cash covers that, open conflict while it covers three
  months, a truce proposed below.
- `Importer` (on `ImportsPlayer`): PL-M7c's imports, preferring a crossing whose toll is within
  `CROSSING_MARGIN_BP` of the cheapest delivery plaza; accepts any truce.

Every strategy keeps its sites crewed (`staff_sites`), which the instrument players do not.

The policies (`buffer_months`, `reserve_months`, `war_months`) are brief question 2's,
tunable-exempt: they describe a player, not the game.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import replace
from typing import ClassVar, Final

from simcore.org.models import OrgState

from plaza.balance.planner import Budget, Policy, Position, Want, interest_added
from plaza.balance.players import (
    HOME,
    MONTHS_PER_YEAR,
    Growth,
    ImportsPlayer,
    Labs,
    Move,
    set_tax,
    war_crew,
)
from plaza.sim.actions import ChangeRole, OpenSearch, Promote
from plaza.sim.books import cash
from plaza.sim.books_actions import BuyFront, PayLeader, SetLaundering
from plaza.sim.books_state import Books
from plaza.sim.books_views import front_type_views
from plaza.sim.conflict import working_members
from plaza.sim.conflict_actions import AnswerTruce, ProposeTruce, SetWarIntensity
from plaza.sim.conflict_state import Conflict, War
from plaza.sim.council import penalised_plazas, rank_at_least, revealed_mid
from plaza.sim.council_actions import AppointHolder, Lobby, Propose, RemoveHolder
from plaza.sim.council_state import LEADER, NO_VOTE, Council
from plaza.sim.fronts import dirty_for_clean, plausible_cents
from plaza.sim.heat_views import organisation_view
from plaza.sim.logistics import route_def
from plaza.sim.logistics_actions import AssignRouteCrew, SetRouteCash
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.recruitment import Recruitment, policy_pay
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import active_units, player_person
from plaza.sim.supply import tier_of
from plaza.sim.supply_actions import AssignSiteCrew, OpenSite, SetSitePlan
from plaza.sim.supply_state import Supply
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory

BP: Final = 10_000  # tunable-exempt: basis points in one
CAUTIOUS: Final = Policy(buffer_months=6, reserve_months=6)  # tunable-exempt (brief Q2)
LAUNDERER: Final = Policy(buffer_months=6, reserve_months=6)  # tunable-exempt (brief Q2)
AGGRESSIVE: Final = Policy(buffer_months=2, reserve_months=3)  # tunable-exempt (brief Q2)
WARLORD: Final = Policy(buffer_months=2, reserve_months=3, war_months=6)  # tunable-exempt
IMPORTER: Final = Policy(buffer_months=3, reserve_months=3)  # tunable-exempt (brief Q2)
HOT_BANDS: Final = ("raised", "high", "severe", "extreme")  # the cautious stop line (heat bands)


class Strategy(Growth):
    """What every strategy shares: a successor named once affordable (brief question 5), and
    truce offers answered by `accepts_truce`."""

    SUCCESSOR_TURN: ClassVar[int] = 12  # tunable-exempt: January of the second year
    SUCCESSORS: ClassVar[int] = 1  # tunable-exempt: members of holder rank kept, at least

    FIRST_HIRE: ClassVar[int] = 0  # tunable-exempt: the first month it may hire in

    def hires(self) -> list[Move]:
        return super().hires() if self.state.turn >= self.FIRST_HIRE else []

    # --- the long game (PL-M20) -----------------------------------------------------------------
    # From January 2017 a strategy recovers from its losses as a sensible player would (TST rule
    # 2). Before then it plays exactly as PL-M10 read it, so no v1 row can move.
    LONG_GAME: ClassVar[int] = 132  # tunable-exempt: January 2017
    REBUILD_BELOW: ClassVar[int] = 20  # tunable-exempt: members under which hiring comes first
    KEPT_SITES: ClassVar[tuple[tuple[str, str, str, str], ...]] = (
        ("field", "makeshift", "cannabis", "field_cultivation"),
        ("field", "makeshift", "cannabis", "greenhouse_cultivation"),
    )  # tunable-exempt: (site kind, tier, product, family): the two fields every start has

    def long_game(self) -> bool:
        return self.state.turn >= self.LONG_GAME

    def rebuilding(self) -> bool:
        members = self.state.sub(Members).active_ids(PLAYER_ORG_ID)
        return self.long_game() and len(members) < self.REBUILD_BELOW

    def rebuild_first(self, moves: list[Move]) -> list[Move]:
        """While it is rebuilding, a successor and hires come before every other want."""
        if not self.rebuilding():
            return moves
        return sorted(moves, key=lambda m: not m[0].key.startswith(("successor:", "hire:")))

    def base_plaza(self) -> int:
        """Where it opens sites: the home plaza at New game; in the long game the home plaza
        while it is held, else the lowest-id plaza it holds."""
        terr = self.state.sub(Territory)
        held = terr.held_ids()
        if not self.long_game() or not held:
            return HOME
        return terr.home_plaza_id if terr.home_plaza_id in held else min(held)

    def unit_name(self, name: str) -> str:
        """Unit names are unique, so in the long game each new crew's carries its id (before
        2017 a second "Route" or "Site" crew is refused, as PL-M10 read it)."""
        if not self.long_game():
            return name
        return f"{name} {self.state.sub(OrgState).next_unit_id}"

    def position(self) -> Position:
        """In the long game, interest added to a missed loan is not taken for a cash cost."""
        p = super().position()
        if not self.long_game():
            return p
        return replace(p, other_costs=max(0, p.other_costs - interest_added(self.state)))

    def kept_sites(self) -> tuple[tuple[str, str, str, str], ...]:
        return self.KEPT_SITES

    def site_moves(self) -> list[Move]:
        """A kept site that is not open (not yet opened, or lost to a raid) is a want of its
        setup and running cost, once `SITE_CREW` members directly under the leader can crew it."""
        base = self.base_plaza()
        open_now = {(s.kind, s.family) for s in self.state.sub(Supply).sites if s.plaza_id == base}
        out: list[Move] = []
        for spec in self.kept_sites():
            kind, tier_key, _product, family = spec
            if (kind, family) in open_now or len(self.root_free()) < self.SITE_CREW:
                continue
            tier = tier_of(self.data, tier_key)
            want = Want(f"site:{family}", tier.setup_cents, tier.running_cents)
            out.append((want, self._open_site(spec)))
        return out

    def _open_site(self, spec: tuple[str, str, str, str]) -> Callable[[], None]:
        def run() -> None:  # `staff_sites` crews it after the month's wants
            kind, tier_key, product, family = spec
            self.attempt(OpenSite(self.base_plaza(), kind, tier_key, product, family))

        return run

    def accepts_truce(self) -> bool:
        return True

    def prepare(self) -> None:
        super().prepare()
        accept = self.accepts_truce()
        for offer in self.state.sub(Conflict).offers:
            self.attempt(AnswerTruce(offer.war_id, accept))

    SITE_CREW: ClassVar[int] = 2  # tunable-exempt: the members a new site waits for

    PRODUCER: ClassVar[str] = "producer"  # tunable-exempt: the role a site crew works in

    def _weight(self, pid: int) -> float:
        person = self.state.sub(Members).person(pid)
        return 0.0 if person is None else self.data.balance.supply.role_weight.of(person.role)

    def _kept(self) -> list[int]:
        """The oldest members directly under the leader, as many as the root's own site needs:
        they work it."""
        from plaza.sim.supply_state import ROOT_CREW

        home = self.state.sub(Supply).site_of_unit(ROOT_CREW)
        keep = 0 if home is None else math.ceil(tier_of(self.data, home.tier).crew_needed)
        return self.root_free()[:keep]

    def _spare(self, weight: Callable[[int], float]) -> list[int]:
        """The other members directly under the leader, heaviest by `weight` first."""
        kept = set(self._kept())
        free = [pid for pid in self.root_free() if pid not in kept]
        return sorted(free, key=lambda pid: (-weight(pid), free.index(pid)))

    def _produce(self, pids: list[int]) -> None:
        """The members work as producers (the Member screen's role)."""
        for pid in pids:
            person = self.state.sub(Members).person(pid)
            if person is not None and person.role != self.PRODUCER:
                self.attempt(ChangeRole(pid, self.PRODUCER))

    def _route_weight(self, pid: int) -> float:
        person = self.state.sub(Members).person(pid)
        return 0.0 if person is None else self.data.balance.logistics.role_weight.of(person.role)

    def crew_routes(self) -> None:
        """Each open route gets a crew of members directly under the leader, couriers first,
        once they can fill its need, and each crew is topped up to it (PL-M10: a sensible
        player crews the routes that carry its cargo and cash home, TST rule 2; PL-M9c ran
        them uncrewed at half capacity). The Routes screen shows each crew and its factor."""
        need_of = self.data.balance.logistics.crew_needed
        spare = self._spare(self._route_weight)
        for route in sorted(self.state.sub(Logistics).routes, key=lambda r: r.route_id):
            need = need_of[route_def(self.data, route.route_id).method]
            unit = route.crew_unit_id
            if unit is None:
                if len(spare) < need or not self.attempt(
                    CreateUnit("crew", self.unit_name("Route"))
                ):
                    continue
                unit = max(u.id for u in active_units(self.state))
                if not self.attempt(AssignRouteCrew(route.route_id, unit)):
                    continue
            crew = [m.person_id for m in self.state.sub(OrgState).members if m.unit_id == unit]
            weight = sum(self._route_weight(pid) for pid in crew)
            while spare and weight < need:
                pid = spare.pop(0)
                if self.attempt(MoveMember(pid, unit)):
                    weight += self._route_weight(pid)

    def staff_sites(self) -> None:
        """Keep each site crewed: an uncrewed site takes the root crew if no site has it, else
        a new crew of members directly under the leader; each crew is then topped up from them,
        producers first and then the oldest, to the crew its tier needs, and its members work
        as producers (PL-M10: a sensible player crews a lab to its need, TST rule 2; PL-M9c
        kept two couriers). Members directly under the leader work the root's site, so as many
        as that site's need stay there, the oldest, and work as producers too. The Sites
        screen shows each crew's members and factor."""
        from plaza.sim.supply_state import ROOT_CREW

        root = self._spare(self._weight)
        for site in sorted(self.state.sub(Supply).sites, key=lambda x: x.id):
            supply = self.state.sub(Supply)
            unit = site.crew_unit_id
            if unit is None:
                if supply.site_of_unit(ROOT_CREW) is None:
                    self.attempt(AssignSiteCrew(site.id, ROOT_CREW))
                    continue
                if len(root) < self.SITE_CREW or not self.attempt(
                    CreateUnit("crew", self.unit_name("Site"))
                ):
                    continue
                unit = max(u.id for u in active_units(self.state))
                self.attempt(AssignSiteCrew(site.id, unit))
            if unit == ROOT_CREW:
                continue
            need = tier_of(self.data, site.tier).crew_needed
            crew = [m.person_id for m in self.state.sub(OrgState).members if m.unit_id == unit]
            while root and (len(crew) < self.SITE_CREW or len(crew) < need):
                pid = root.pop(0)
                if self.attempt(MoveMember(pid, unit)):
                    crew.append(pid)
            self._produce(crew)
        self._produce(self._kept())  # and so do the members working the root's own site

    def cash_home(self) -> None:
        """Cash runs on every open route (PL-M10: a sensible player brings its sales home on
        each route it runs, as PL-M7c's imports player does, rather than borrowing against cash
        stranded in the markets, TST rule 2). The Shipments screen shows the cash away."""
        for route in self.state.sub(Logistics).routes:
            if not route.cash:
                self.attempt(SetRouteCash(route.route_id, True))

    def moves(self) -> None:
        super().moves()
        self.staff_sites()
        self.crew_routes()
        self.cash_home()

    def successor_moves(self) -> list[Move]:
        """From `SUCCESSOR_TURN`, while no member holds the council's holder rank, the
        longest-serving member promoted to it: a want costing the rise in their pay. PL-M20: and
        while more plazas want a holder than members of that rank are free to hold one."""
        state, data = self.state, self.data
        if state.turn < self.SUCCESSOR_TURN:
            return []
        members = state.sub(Members)
        rank = data.balance.council.holder_min_rank
        wanted = len(self.unheld()) + 1  # one more, for the successor
        ranked, in_place = 0, 0
        staff = []
        for e in members.employments:
            p = members.person(e.person_id)
            if e.entity_id != PLAYER_ORG_ID or e.status != "active" or p is None:
                continue
            if p.founding_member or p.id == player_person(state):  # the leader, first or later
                continue
            if rank_at_least(data, p.level, rank):
                ranked += state.sub(Council).holder(p.id) is None
                in_place += 1
                continue
            staff.append((e.start_turn, p.id, e.salary_cents, p))
        if not staff or (in_place >= self.SUCCESSORS and ranked >= wanted - 1):
            return []
        _start, pid, salary, person = min(staff, key=lambda x: (x[0], x[1]))
        policy = state.sub(Recruitment).pay_policy
        rise = policy_pay(data.balance, policy, replace(person, level=rank)) - salary
        monthly = max(0, -(-rise // MONTHS_PER_YEAR))
        return [(Want(f"successor:{pid}", 0, monthly), self._promote(pid, rank))]

    # --- plaza holders (PL-M20; Reece, 2026-12-27) ---------------------------------------------
    HOLDERS_FROM: ClassVar[int] = 0  # tunable-exempt: from the first month
    KEEP_ABOVE: ClassVar[float] = 45.0  # tunable-exempt: shown confidence it acts below
    TAKE_BACK_AFTER: ClassVar[int] = 3  # tunable-exempt: months shown below the line

    def unheld(self) -> list[int]:
        """The held plazas the Council screen shows losing control for want of a holder: the
        leader holds `leader_direct_max` directly without loss, and a holder keeps most of a
        plaza's tax, so a sensible player appoints to these and no others."""
        if self.state.turn < self.HOLDERS_FROM or self.state.sub(Council).standing != LEADER:
            return []
        return sorted(penalised_plazas(self.state, self.data))

    def appoint_holders(self) -> None:
        """Each such plaza to the free member of rank whose shown loyalty is best (the revealed
        range's midpoint; the lower id on a tie), never one it took a plaza back from."""
        for plaza_id in self.unheld():
            state = self.state
            members, council = state.sub(Members), state.sub(Council)
            rank = self.data.balance.council.holder_min_rank
            free = [
                p
                for pid in members.active_ids(PLAYER_ORG_ID)
                if pid != player_person(state)
                and council.holder(pid) is None
                and (p := members.person(pid)) is not None
                and rank_at_least(self.data, p.level, rank)
                and pid not in {f.person_id for f in council.former}
            ]
            if not free:
                return
            best = max(free, key=lambda p: (sum(revealed_mid(state, p, "loyalty")), -p.id))
            self.attempt(AppointHolder(plaza_id, best.id))

    def keep_council(self) -> None:
        """What the Council screen offers a leader whose holders are losing confidence. While the
        December agenda is open and a holder is below `KEEP_ABOVE`, a tribute rule one step
        lower, and a word with each holder. After `TAKE_BACK_AFTER` months below the deposition
        line, the plaza of the least confident holder taken back."""
        council = self.state.sub(Council)
        if council.standing != LEADER or not council.holders:
            return
        cb = self.data.balance.council
        lowest = min(council.holders, key=lambda h: (h.confidence, h.person_id))
        if lowest.confidence < self.KEEP_ABOVE:
            for m in council.open_motions():
                if m.kind != "tribute":
                    continue
                rate = max(cb.tribute.min_rate_bp, council.rate_bp - cb.tribute.step_bp)
                if m.proposal != rate:
                    self.attempt(Propose(m.id, rate))
                for s in council.seats_of(m.id):
                    if s.fixed == NO_VOTE and not s.sitdown:
                        self.attempt(Lobby(m.id, s.person_id, "sitdown"))
        if council.months_low >= self.TAKE_BACK_AFTER and council.open_challenge() is None:
            self.attempt(RemoveHolder(lowest.plaza_id))

    def before_turn(self) -> None:
        super().before_turn()
        if self.active and self.state.turn >= self.HOLDERS_FROM:
            self.keep_council()
            self.appoint_holders()

    def _promote(self, pid: int, rank: str) -> Callable[[], None]:
        def run() -> None:
            for _ in self.data.roles.ranks:  # one rank a step, never past `rank`
                p = self.state.sub(Members).person(pid)
                if p is None or rank_at_least(self.data, p.level, rank):
                    return
                if not self.attempt(Promote(pid)):
                    return

        return run


# --- cautious and launderer ---------------------------------------------------------------------


class Cautious(Strategy):
    """Stage 2 at its budget's pace, one greenhouse beside the start field (either reopened
    if lost), the start route, light tax; heat raised
    or worse stops its growth and lowers its plans a step a month; a retail front laundering
    at plausible; never a war, any truce accepted. It claims no plazas."""

    policy = CAUTIOUS
    target = 24  # tunable-exempt: stage 2 begins at 20 members; a few to spare
    GREENHOUSE: ClassVar[tuple[str, str, str, str]] = (
        "field",
        "makeshift",
        "cannabis",
        "greenhouse_cultivation",
    )  # tunable-exempt: (site kind, tier, product, family)
    TAX: ClassVar[str] = "light"  # tunable-exempt
    FRONT_TYPES: ClassVar[tuple[str, ...]] = ("retail",)  # tunable-exempt: in buying order

    def setup(self) -> None:
        super().setup()
        set_tax(self, self.TAX)

    def hot(self) -> bool:
        """Organisation heat raised or worse (the Heat screen's band)."""
        band = organisation_view(self.state, self.data, self.balances).band
        return band in HOT_BANDS

    def prepare(self) -> None:
        super().prepare()
        if self.state.turn % MONTHS_PER_YEAR == 0:
            set_tax(self, self.TAX)

    def production(self, budget: Budget) -> None:
        if not self.hot():
            super().production(budget)
            return
        for site in sorted(self.state.sub(Supply).sites, key=lambda x: x.id):
            plan = max(self.PLAN_STEP, site.plan_pct - self.PLAN_STEP)
            if plan != site.plan_pct:
                self.attempt(SetSitePlan(site.id, plan))

    def wants(self) -> list[Move]:
        laundering = self.laundering_moves()
        if self.hot():
            return laundering  # no growth while heat is raised or worse
        return self.rebuild_first(
            [
                *self.successor_moves(),
                *self.site_moves(),
                *laundering,
                *self.front_moves(),
                *super().wants(),
            ]
        )

    def moves(self) -> None:
        """No claims: the cautious player keeps to the plazas it starts with."""
        self.staff_sites()

    def before_turn(self) -> None:
        super().before_turn()
        budget = self.budget
        if budget is None:
            return
        for front in self.state.sub(Books).fronts:  # a front whose want was refused pauses
            if front.planned_cents and not budget.grants(f"launder:{front.id}"):
                self.attempt(SetLaundering(front.id, 0))

    # --- sites -------------------------------------------------------------------------------

    def kept_sites(self) -> tuple[tuple[str, str, str, str], ...]:
        """The sites it keeps open in the home plaza, (kind, tier, product, family): the start
        field and the greenhouse."""
        return (("field", "makeshift", "cannabis", "field_cultivation"), self.GREENHOUSE)

    # --- fronts and laundering -------------------------------------------------------------

    def front_cost(self, price: int, fee: int, leakage: int) -> int:
        """Dirty cash a front costs: its price less the clean cash held, sent through its
        bridge at its fee and the cash-purchase premium (the Books screen's figures)."""
        _dirty, clean = cash(self.balances, PLAYER_ORG_ID)
        short = price - max(0, clean)
        fee += self.data.balance.books.cash_purchase_premium_bp
        if short <= 0 or fee >= BP:
            return 0
        return dirty_for_clean(short, fee, leakage)[0]

    def next_front(self) -> tuple[str, int, int, int] | None:
        """(type key, plaza id, price, dirty cost) of the next front to buy: the first type
        in `FRONT_TYPES` that a held plaza where it may open does not have yet."""
        books = self.state.sub(Books)
        views = {v.key: v for v in front_type_views(self.state, self.data)}
        for key in self.FRONT_TYPES:
            v = views.get(key)
            if v is None:
                continue
            for plaza_id in sorted(v.plaza_ids):
                if any(f.type == key for f in books.fronts_at(plaza_id)):
                    continue
                cost = self.front_cost(v.price_cents, v.fee_bp, v.leakage_bp)
                return key, plaza_id, v.price_cents, cost
        return None

    def front_moves(self) -> list[Move]:
        nxt = self.next_front()
        if nxt is None:
            return []
        key, plaza_id, _price, cost = nxt
        return [(Want(f"front:{key}:{plaza_id}", cost, 0), self._buy_front(key, plaza_id))]

    def _buy_front(self, key: str, plaza_id: int) -> Callable[[], None]:
        def run() -> None:
            self.attempt(BuyFront(key, plaza_id))

        return run

    def laundering_moves(self) -> list[Move]:
        """Each front laundering its plausible amount at standard revenue, never above: a want
        of that much a month."""
        out: list[Move] = []
        for front in self.state.sub(Books).fronts:
            ftype = self.data.front_types.by_key(front.type)
            if ftype is None:
                continue
            amount = plausible_cents(ftype, ftype.revenue_cents)
            out.append((Want(f"launder:{front.id}", 0, amount), self._launder(front.id, amount)))
        return out

    def _launder(self, front_id: int, amount: int) -> Callable[[], None]:
        def run() -> None:
            front = self.state.sub(Books).front(front_id)
            if front is not None and front.planned_cents != amount:
                self.attempt(SetLaundering(front_id, amount))

        return run


class Launderer(Cautious):
    """The Accountant: the cautious player's production, a front of each type it can afford
    in each held plaza (cheapest first), each laundering at plausible; each December the
    leader is paid the clean cash above the next front's price."""

    background = "accountant"
    policy = LAUNDERER
    FRONT_TYPES = ("retail", "hospitality", "transport", "construction", "property")

    FILL_MONTHS: ClassVar[int] = 12  # tunable-exempt: months of laundering its dirty cash fills

    def front_moves(self) -> list[Move]:
        """The next front only while its dirty cash at home is more than its fronts launder
        in `FILL_MONTHS` at plausible (PL-M10: a sensible launderer buys laundering it can
        fill, TST rule 2; PL-M9c's bought every type in every held plaza). The Books screen
        shows the cash and each front's plausible amount."""
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        capacity = 0
        for front in self.state.sub(Books).fronts:
            ftype = self.data.front_types.by_key(front.type)
            if ftype is not None:
                capacity += plausible_cents(ftype, ftype.revenue_cents)
        if dirty <= self.FILL_MONTHS * capacity:
            return []
        return super().front_moves()

    def moves(self) -> None:
        super().moves()
        if self.state.turn % MONTHS_PER_YEAR != MONTHS_PER_YEAR - 1:
            return
        _dirty, clean = cash(self.balances, PLAYER_ORG_ID)
        nxt = self.next_front()
        keep = 0 if nxt is None else nxt[2]
        if clean > keep:
            self.attempt(PayLeader(clean - keep))


class LaundererOver(Launderer):
    """PL-M10's probe (T-M10-3), not a strategy: the launderer laundering `OVER_BP` of each
    front's plausible amount, to read whether laundering above it draws the agency."""

    OVER_BP: ClassVar[int] = 15_000  # tunable-exempt: 150% of plausible (brief, T-M10-3)

    def laundering_moves(self) -> list[Move]:
        out: list[Move] = []
        for front in self.state.sub(Books).fronts:
            ftype = self.data.front_types.by_key(front.type)
            if ftype is None:
                continue
            amount = plausible_cents(ftype, ftype.revenue_cents) * self.OVER_BP // BP
            out.append((Want(f"launder:{front.id}", 0, amount), self._launder(front.id, amount)))
        return out


# --- aggressive, warlord and importer ------------------------------------------------------------


class Aggressive(Strategy, Labs):
    """PL-M5b's aggressive moves with PL-M7c's labs, at its budget's pace; any truce
    accepted."""

    # tunable-exempt: April 2006 (PL-M20). Last month's costs, which the budget reads, first cover
    # supply, cash runs and an instalment together in the third month. With two months' costs in
    # hand, hiring in the second month left seeds 17 and 23 insolvent by their own growth.
    FIRST_HIRE = 3

    policy = AGGRESSIVE

    SEARCHES: ClassVar[int] = 3  # tunable-exempt: vouched searches it keeps open at once
    HIRES_A_MONTH: ClassVar[int] = 4  # tunable-exempt: offers it makes in a month at most

    def hires(self) -> list[Move]:
        """`Growth`'s hires, at most `HIRES_A_MONTH` offers a month and none while a lab is due
        and not yet open, as PL-M7c's imports player holds (PL-M10: with several searches open
        a sensible player still hires in batches its sales can carry, and saves for the lab it
        plans, TST rule 2)."""
        if self.lab_moves() and not self.rebuilding():
            return []
        return super().hires()[: self.HIRES_A_MONTH]

    SEARCH_ROLES: ClassVar[tuple[str, ...]] = ("producer", "courier")  # tunable-exempt

    def prepare(self) -> None:
        if self.state.turn % MONTHS_PER_YEAR == 0:
            set_tax(self, "heavy")
        super().prepare()
        self.more_searches()

    def more_searches(self) -> None:
        """Up to `SEARCHES` vouched searches open while it is under its headcount, each
        sponsored by a different member, producers before couriers (PL-M10: a sensible
        aggressive player recruits through more than one member, TST rule 2; PL-M9c's kept the
        one search every strategy keeps). The Recruitment screen shows the open searches."""
        rec = self.state.sub(Recruitment)
        members = self.state.sub(Members).active_ids(PLAYER_ORG_ID)
        if len(members) >= self.target:
            return
        open_ = [s for s in rec.searches if s.status == "open"]
        sponsors = {s.actor_id for s in open_}
        free = [pid for pid in sorted(members) if pid not in sponsors]
        for n in range(len(open_), self.SEARCHES):
            if not free:
                return
            role = self.SEARCH_ROLES[n % len(self.SEARCH_ROLES)]
            self.attempt(OpenSearch(free.pop(0), self._home_zone(), role, "vouched"))

    def wants(self) -> list[Move]:
        kept = self.site_moves() if self.long_game() else []
        return self.rebuild_first([*self.successor_moves(), *kept, *super().wants()])


class Warlord(Aggressive):
    """`Aggressive`, going to war from January 2007 (PL-M7b's war: a crew of `WAR_CREW` sent to
    the lowest-id rival plaza next to one it holds) once its growth budget holds `war_months`
    of an all-out war's cost. At war, a month's cost is held back from growth for `war_months`;
    it fights all-out while its dirty cash covers `war_months` of an all-out month, at open
    conflict while it covers `TRUCE_MONTHS`, and proposes a truce below that (PL-M7b's three
    months). It refuses a rival's truce offer while it can fight on."""

    policy = WARLORD
    WAR_TURN: ClassVar[int] = 12  # tunable-exempt: January 2007
    WAR_CREW: ClassVar[int] = 6  # tunable-exempt: PL-M7b's crew
    TRUCE_MONTHS: ClassVar[int] = 3  # tunable-exempt: PL-M7b's truce line
    war_id: int | None = None

    def war(self) -> War | None:
        return None if self.war_id is None else self.state.sub(Conflict).war(self.war_id)

    def all_out_cost(self, committed: int) -> int:
        """An all-out month's cost for `committed` members (the war report's rates)."""
        rate = self.data.balance.conflict.intensities["all_out"].cost_cents
        return rate * max(1, committed)

    def committed(self, war: War) -> int:
        return sum(len(working_members(self.state, p)) for p in war.plazas)

    def months_left(self, war: War) -> int:
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        return max(0, dirty) // self.all_out_cost(self.committed(war))

    def accepts_truce(self) -> bool:
        war = self.war()
        return war is None or not war.active or self.months_left(war) < self.TRUCE_MONTHS

    def reserves(self) -> tuple[Want, ...]:
        war = self.war()
        if war is None or not war.active:
            return super().reserves()
        cost = self.all_out_cost(self.committed(war))
        return (*super().reserves(), Want("war", 0, cost))

    def wants(self) -> list[Move]:
        out = super().wants()
        if self.war_id is None and self.state.turn >= self.WAR_TURN:
            cost = self.all_out_cost(self.WAR_CREW) * self.policy.war_months
            out = [(Want("war", cost, 0), self.open_war), *out]
        return out

    def before_turn(self) -> None:
        war = self.war()
        side = None if war is None else war.side_of(PLAYER_ORG_ID)
        if war is not None and war.active and war.months > 0 and side is not None:
            left = self.months_left(war)
            if left >= self.policy.war_months:
                level = "all_out"
            elif left >= self.TRUCE_MONTHS:
                level = "open_conflict"
            else:
                level = ""
                self.attempt(ProposeTruce(war.id))
            if level and war.intensity(side) != level:
                self.attempt(SetWarIntensity(war.id, level))
        super().before_turn()

    def open_war(self) -> None:
        crew = war_crew(self, self.WAR_CREW)
        if crew is None:
            return
        unit_id, target = crew
        before = {w.id for w in self.state.sub(Conflict).wars}
        if not self.attempt(AssignUnit(unit_id, target)):
            return
        new = [w for w in self.state.sub(Conflict).wars if w.id not in before]
        if new:
            self.war_id = new[0].id
            self.attempt(SetWarIntensity(new[0].id, "all_out"))


class Importer(Strategy, ImportsPlayer):
    """PL-M7c's imports player through the planner, preferring a crossing whose toll is
    within `CROSSING_MARGIN_BP` of the cheapest (PL-M9a follow-up), so more lots travel on."""

    policy = IMPORTER
    CROSSING_MARGIN_BP: ClassVar[int] = 500  # tunable-exempt: five points of toll

    def lane_rank(self, toll_bp: int, plaza_kind: str) -> int:
        return toll_bp - self.CROSSING_MARGIN_BP if plaza_kind == "crossing" else toll_bp

    def wants(self) -> list[Move]:
        kept = self.site_moves() if self.long_game() else []
        return self.rebuild_first([*self.successor_moves(), *kept, *super().wants()])


STRATEGIES: Final[dict[str, type[Strategy]]] = {
    "cautious": Cautious,
    "aggressive": Aggressive,
    "launderer": Launderer,
    "warlord": Warlord,
    "importer": Importer,
}
