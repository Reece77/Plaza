"""The rivals phase (PL-M7a sub-task 4; spec 12.1-12.2; PL-0002 slot `progress`).

Each active rival, in id order, runs one month at lower fidelity on one generator from
`rival_org`, key `(*rival_key,)`, drawing in a fixed order: one output noise per product (in
product id order, drawn whether or not it makes the product), then in December the AI
(`plaza.sim.rivals_ai`) and its poaching. Before them, every holding runs through sim-core's
`run_areas` (`plaza.sim.rivals_holdings`, on `rival_org` keyed by area).

A rival's month: its output is offered to the market (sold in the markets phase, where demand
is shared, `plaza.sim.rivals_market`); it pays supply and haul on that output, payroll on its
pools and tolls to the holders on its routes, and takes plaza tax from its holdings. Its
morale follows its cash against its costs; its pools grow when cash allows and shrink when
morale is low; its heat rises with output and holdings and decays; its council's confidence
steps toward a target from its earnings and losses (PT-0007's rule). It launders a share of
its dirty cash above a floor across the declared bridge `launder.rival`.

Money is real: the month's amounts collect on the rival as `pending` and post as one
balanced summary entry in the dirty book under its entity id, once sales are known
(`close_rivals_month`); laundering is the bridge's two linked entries. No per-member or
per-lot record is kept (turn time).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from fractions import Fraction
from typing import Final

from simcore.governance import Body
from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.ledger import LedgerBalances, LedgerEntry, LedgerLine, account_balance
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.conflict_state import Conflict
from plaza.sim.corridors import traffic_income_cents
from plaza.sim.data_models import GameData
from plaza.sim.precursors.race import rival_terms
from plaza.sim.precursors.timeline import era_now
from plaza.sim.research.modifiers import scale, scale_float
from plaza.sim.research.rivals import rival_factor_bp
from plaza.sim.rivals_ai import _news, decide
from plaza.sim.rivals_data import BP
from plaza.sim.rivals_gen import ensure_rivals, splinters_to_rivals
from plaza.sim.rivals_holdings import holdings_month
from plaza.sim.rivals_state import HistoryRow, Rival, Rivals
from plaza.sim.state import SaveInfo
from plaza.sim.territory import tax_base_cents

STREAM: Final = "rival_org"
LAUNDER_BRIDGE: Final = "launder.rival"

SALES: Final = "D4000_sales"
TAX: Final = "D4100_plaza_tax"
TOLLS_IN: Final = "D4200_tolls_received"
PAYROLL: Final = "D5000_payroll"
SUPPLY: Final = "D5100_supply"
LOGISTICS: Final = "D5200_logistics"
INCOME_ACCOUNTS: Final = frozenset({SALES, TAX, TOLLS_IN})

MEMBERS_BANDS: Final = ("handful", "crew", "network", "organisation", "empire")
MEMBERS_LINES: Final = (10, 30, 80, 150)  # tunable-exempt: band edges for display only
DECEMBER: Final = 12


@dataclass(frozen=True, slots=True)
class RivalsMonth:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def month_of(state: CoreState) -> tuple[int, int]:
    return turn_to_ym(state.turn, state.meta.start_ym)


def members_band(members: int) -> str:
    return MEMBERS_BANDS[sum(members >= line for line in MEMBERS_LINES)]


def dirty_cash(balances: LedgerBalances, rival_id: int) -> int:
    return account_balance(balances, rival_id, DIRTY_CASH)


def unlocked_products(data: GameData, year: int, month: int) -> set[str]:
    return {p.key for p in data.products.products if (year, month) >= p.unlock_ym}


def template_members(data: GameData, rival: Rival) -> int:
    return max(sum(data.rivals.size(rival.size).pools.values()), 1)


def monthly_costs(data: GameData, rival: Rival) -> int:
    """Payroll and supply at full output: the yardstick for its cash in months."""
    flows = data.balance.rivals.flows
    by_key = {p.key: p for p in data.products.products}
    supply = sum(
        n * by_key[p].ref_price_cents * flows.cost_bp.get(p, 0) // BP for p, n in rival.capacity
    )
    return rival.members * flows.pay_cents + supply


def rivals_month(
    state: CoreState, rng: RngFactory, data: GameData, balances: LedgerBalances
) -> RivalsMonth:
    """The rivals phase's body (module docstring)."""
    if not data.balance.rivals.enabled:
        return RivalsMonth(state, (), ())
    state, entries = ensure_rivals(state, rng, data)
    state = splinters_to_rivals(state, rng, data)  # PL-M6's splits since last month
    out: list[LedgerEntry] = list(entries)
    logs: list[LogItem] = []
    if not state.sub(Rivals).active():
        return RivalsMonth(state, tuple(out), ())
    state = holdings_month(state, rng, data)
    state = _claims_won(state, data)
    year, month = month_of(state)
    difficulty = state.sub(SaveInfo).difficulty
    for rival in state.sub(Rivals).active():
        gen = rng.stream(state.turn, "rival_org", *rival.rival_key)  # STREAM
        noise = [round(float(gen.normal(0.0, 1.0)) * 10_000) for _ in data.products.products]
        cash = dirty_cash(balances, rival.id)
        rival = _month(state, data, rival, noise, cash, year, month)
        state = state.with_sub(state.sub(Rivals).put(rival))
        state, paid = _route_tolls(state, data, rival.id)
        out += paid
        if month == DECEMBER:
            state, decided = decide(
                state, rng, data, rival.id, gen, cash, monthly_costs(data, rival), difficulty
            )
            logs += decided
            state = _maybe_split(state, rng, data, rival.id, float(gen.random()), year)
        bridge = _launder(data, rival, cash, state.turn)
        out += bridge
    if month == DECEMBER:
        state = _december(state, data, year)
    rivals = state.sub(Rivals)
    if len(rivals.news) > data.balance.rivals.news_kept:
        state = state.with_sub(replace(rivals, news=rivals.news[-data.balance.rivals.news_kept :]))
    return RivalsMonth(state, tuple(out), tuple(logs))


def _maybe_split(
    state: CoreState, rng: RngFactory, data: GameData, rival_id: int, u: float, year: int
) -> CoreState:
    """December: a council whose mean confidence is below `split_line` may split (brief
    sub-task 10): the chance is `split_bp` scaled to the line, times `violence_split` in the
    violence years. A third of each pool and the last plaza it took (if it holds more than
    one) leave as a new splinter rival under its newest lieutenant. One draw, always made."""
    from plaza.sim.rivals_gen import splinter_rival

    bal = data.balance.rivals
    rival = state.sub(Rivals).rival(rival_id)
    if rival is None or not rival.active:
        return state
    mean = rival.body.mean_confidence()
    line = bal.council.split_line
    if mean >= line:
        return state
    chance = bal.council.split_bp * (line - mean) / line
    if violence_year(data, year):
        chance *= bal.ai.violence_split
    if u * BP >= chance or len(rival.figures) < 2:
        return state
    held = sorted(
        (h for h in rival.holdings if not h.claim), key=lambda h: (h.since_turn, h.plaza_id)
    )
    plaza_id = held[-1].plaza_id if len(held) > 1 else None
    leaving = {p.role: p.members // 3 for p in rival.pools if p.members // 3 > 0}
    pools = tuple(replace(p, members=p.members - leaving.get(p.role, 0)) for p in rival.pools)
    figure = rival.figures[-1]
    rival = replace(
        rival,
        pools=pools,
        figures=rival.figures[:-1],
        body=replace(
            rival.body,
            members=tuple(m for m in rival.body.members if m.person_id != figure.person_id),
        ),
    )
    if plaza_id is not None:
        rival = rival.drop_holding(plaza_id)
    state = state.with_sub(state.sub(Rivals).put(rival))
    state, _ = splinter_rival(
        state, rng, data, leader_name=figure.name, plaza_id=plaza_id, members=leaving,
        parent_id=rival.id, turn=state.turn,
    )  # fmt: skip
    return state


def violence_year(data: GameData, year: int) -> bool:
    """The violence series' years (policy_shocks.yaml) up to `violence_until_year`."""
    ai = data.balance.rivals.ai
    shock = next((s for s in data.policy_shocks.shocks if s.id == ai.violence_shock), None)
    return shock is not None and shock.ym[0] <= year <= ai.violence_until_year


def _claims_won(state: CoreState, data: GameData) -> CoreState:
    """A rival's claim is held once its control reaches PL-M3a's `contest_clear_bp`."""
    clear = data.balance.territory.control.contest_clear_bp
    names = {p.id: p.name for p in data.plazas.plazas}
    at_war = state.sub(Conflict).contested_ids()  # PL-M7b: a claim in a war waits for its end
    for rival in state.sub(Rivals).active():
        for h in rival.holdings:
            if h.claim and h.control_bp >= clear and h.plaza_id not in at_war:
                rival = rival.put_holding(replace(h, claim=False, since_turn=state.turn))
                state = state.with_sub(state.sub(Rivals).put(rival))
                state = _news(state, rival.id, "expand", "plaza", h.plaza_id,
                              f"{{name}} took {names[h.plaza_id]}.")  # fmt: skip
    return state


def _month(
    state: CoreState,
    data: GameData,
    rival: Rival,
    noise: list[int],
    cash: int,
    year: int,
    month: int,
) -> Rival:
    bal = data.balance.rivals
    flows = bal.flows
    turn = state.turn
    if month == 1:
        rival = replace(rival, lost_this_year=0)
    quiet = rival.quiet_until >= turn
    # PL-M11: the rival's research, through its four keys (each untouched at 10,000)
    r_cap, r_costs, r_heat, r_attrition = (
        rival_factor_bp(state, data, rival.id, k)
        for k in ("capacity", "costs", "heat", "attrition")
    )
    # output: capacity x members factor x noise (x the quiet share), unlocked products only
    factor = min(rival.members / template_members(data, rival), 1.0)
    live = unlocked_products(data, year, month)
    offered: list[tuple[str, int]] = []
    now = era_now(state, data)  # PL-M12: what controls did to the family it works in
    eras = {p: rival_terms(state, data, now, rival.id, p) for p, _ in rival.capacity}
    for product, z in zip(data.products.products, noise, strict=True):
        cap = rival.capacity_of(product.key)
        if cap <= 0 or product.key not in live:
            continue
        sd = flows.output_noise_sd_bp
        lots = scale_float(cap * factor * (BP + z * sd // 10_000) / BP, r_cap)
        lots = scale_float(lots, eras[product.key][0])
        if quiet:
            lots = lots * bal.quiet.output_bp / BP
        if (n := max(int(lots), 0)) > 0:
            offered.append((product.key, n))
    by_key = {p.key: p for p in data.products.products}
    supply = scale(
        sum(
            scale(n * by_key[p].ref_price_cents * flows.cost_bp.get(p, 0) // BP, eras[p][1])
            for p, n in offered
        ),
        r_costs,
    )
    payroll = rival.members * flows.pay_cents
    terms = data.balance.territory
    plazas = {p.id: p for p in data.plazas.plazas}
    tax = sum(
        tax_base_cents(terms, plazas[h.plaza_id]) * h.control_bp // BP
        for h in rival.holdings
        if not h.claim
    )
    rival = replace(rival, offered=tuple(offered), last_sold=())
    rival = rival.add_pending(SUPPLY, supply).add_pending(PAYROLL, payroll).add_pending(TAX, tax)
    # PL-M14: a plaza outside the northern corridor earns its holder the region's traffic
    traffic = sum(
        traffic_income_cents(data, h.plaza_id) * h.control_bp // BP
        for h in rival.holdings
        if not h.claim
    )
    rival = rival.add_pending(TOLLS_IN, traffic)
    tax += traffic  # its income, for morale
    # morale follows pay against cash
    costs = supply + payroll
    target = flows.morale_paid if cash + tax >= costs else flows.morale_short
    morale = rival.morale + (target - rival.morale) * flows.morale_drift_bp / BP
    # pools: growth when cash allows and staffing is short; attrition at low morale
    held = max(len(rival.held_ids()), 1)
    want = flows.target_members_per_plaza * held
    grow = cash >= flows.grow_months_cash * max(costs, 1) and rival.members < want and not quiet
    loss_bp = flows.attrition_bp * max(0.0, 50.0 - morale) / 50.0  # tunable-exempt: the midline
    loss_bp = scale_float(loss_bp, r_attrition)
    pools = []
    lost = 0
    for pool in rival.pools:
        n = pool.members
        if grow and n > 0:
            n += max(1, n * flows.grow_bp // BP)
        gone = int(n * loss_bp // BP)
        lost += gone
        pools.append(replace(pool, members=max(n - gone, 0)))
    # heat: decay, then output and holdings (going quiet decays faster)
    hb = bal.heat
    decay = hb.decay_bp + (hb.quiet_decay_bp if quiet else 0)
    shipped = sum(n for _, n in offered)
    heat = rival.heat_bp - rival.heat_bp * decay // BP
    heat += scale(
        hb.per_1000_lots_bp * shipped // 1000 + hb.per_plaza_bp * len(rival.held_ids()), r_heat
    )
    return replace(
        rival,
        morale=min(max(morale, 0.0), 100.0),
        pools=tuple(pools),
        lost_this_year=rival.lost_this_year + lost,
        recruiting_turn=turn if grow else rival.recruiting_turn,
        heat_bp=min(max(heat, 0), BP),
        body=_council(bal.council, rival),
    )


def _route_tolls(
    state: CoreState, data: GameData, rival_id: int
) -> tuple[CoreState, tuple[LedgerEntry, ...]]:
    """The tolls a rival's routes pay this month (brief sub-task 7): `toll_value_bp` of its
    cargo's value, split evenly over its routes, pays `toll_bp` at every plaza on the path it
    does not hold, times the holder's toll factor (the player's is 1). The player's share
    posts at once as dirty income with the route and plaza as dimensions; another rival's
    joins its month; an unaligned plaza's is paid to no one."""
    from plaza.sim.holders import holder_of
    from plaza.sim.state import PLAYER_ORG_ID

    rivals = state.sub(Rivals)
    rival = rivals.rival(rival_id)
    if rival is None or not rival.routes or not rival.offered:
        return state, ()
    flows, toll_bp = data.balance.rivals.flows, data.balance.logistics.toll_bp
    by_key = {p.key: p for p in data.products.products}
    value = sum(n * by_key[p].ref_price_cents for p, n in rival.offered)
    per_route = value * flows.toll_value_bp // BP // len(rival.routes)
    plazas = {p.key: p for p in data.plazas.plazas}
    entries: list[LedgerEntry] = []
    paid = 0
    for route_id in rival.routes:
        route = data.routes.route(route_id)
        if route is None:
            continue
        for key in route.path:
            pid = plazas[key].id
            holder = holder_of(state, pid)
            if holder == rival.id:
                continue
            other = rivals.rival(holder) if holder > PLAYER_ORG_ID else None
            factor = data.rivals.personality(other.personality).toll_factor_bp if other else BP
            cents = per_route * toll_bp * factor // (BP * BP)
            if cents <= 0:
                continue
            paid += cents
            if holder == PLAYER_ORG_ID:
                entries.append(
                    LedgerEntry(
                        turn=state.turn,
                        entity_id=PLAYER_ORG_ID,
                        memo="Toll received",
                        lines=(
                            LedgerLine(DIRTY_CASH, cents),
                            LedgerLine(
                                TOLLS_IN,
                                -cents,
                                dims=(("plaza", key), ("route", str(route_id))),
                            ),
                        ),
                        book=DIRTY,
                    )
                )
            elif other is not None:
                rivals = rivals.put(other.add_pending(TOLLS_IN, cents))
    rival = rivals.rival(rival_id)
    assert rival is not None
    rivals = rivals.put(rival.add_pending(LOGISTICS, paid))
    return state.with_sub(rivals), tuple(entries)


def _council(terms: object, rival: Rival) -> Body:
    """Each figure's confidence steps toward 50 + earnings - losses (PT-0007's rule)."""
    from plaza.sim.rivals_data import CouncilTerms

    assert isinstance(terms, CouncilTerms)
    costs = max(rival.last_costs_cents, 1)
    profit = min(max(rival.last_profit_cents, -costs), costs)
    ratio = float(Fraction(profit, costs))  # exact: money never meets a float (ADR-0003)
    target = 50.0 + terms.earnings_span * ratio - terms.losses_per_member * rival.lost_this_year
    target = min(max(target, 0.0), 100.0)
    members = tuple(
        replace(m, confidence=m.confidence + (target - m.confidence) * terms.drift_bp / BP)
        for m in rival.body.members
    )
    return replace(rival.body, members=members)


def _launder(data: GameData, rival: Rival, cash: int, turn: int) -> tuple[LedgerEntry, ...]:
    from simcore.kernel.ledger import bridge_transfer

    from plaza.sim.books import chart

    flows = data.balance.rivals.flows
    share = data.balance.rivals.launder.share_bp if rival.launder_until >= turn else 0
    share = max(share, flows.launder_share_bp)
    amount = (cash - flows.launder_floor_cents) * share // BP
    if amount <= 0:
        return ()
    t = bridge_transfer(
        chart(data),
        LAUNDER_BRIDGE,
        turn=turn,
        entity_id=rival.id,
        memo="Laundered",
        amount=amount,
        link=f"rival-{rival.id}-{turn}",
    )
    return (t.sent, t.received)


def close_rivals_month(
    state: CoreState, data: GameData
) -> tuple[CoreState, tuple[LedgerEntry, ...]]:
    """After the markets phase: each active rival's summary entry in the dirty book (sales,
    tax, tolls received; supply, payroll, tolls paid; cash the balance), and its month's
    profit and costs for the council's term."""
    rivals = state.sub(Rivals)
    entries: list[LedgerEntry] = []
    for rival in rivals.active():
        lines = []
        net = 0
        income = costs = 0
        for account, cents in rival.pending:
            if cents == 0:
                continue
            if account in INCOME_ACCOUNTS:
                lines.append(LedgerLine(account, -cents))
                net += cents
                income += cents
            else:
                lines.append(LedgerLine(account, cents))
                net -= cents
                costs += cents
        if lines and net != 0:
            lines.append(LedgerLine(DIRTY_CASH, net))
        if len(lines) >= 2:
            entries.append(
                LedgerEntry(
                    turn=state.turn,
                    entity_id=rival.id,
                    memo="The month's business",
                    lines=tuple(lines),
                    book=DIRTY,
                )
            )
        rivals = rivals.put(
            replace(
                rival, pending=(), offered=(), last_profit_cents=income - costs,
                last_costs_cents=costs,
            )
        )  # fmt: skip
    return state.with_sub(rivals), tuple(entries)


def _december(state: CoreState, data: GameData, year: int) -> CoreState:
    """Each organisation's History row for the year (the player's too)."""
    from plaza.sim.members import Members
    from plaza.sim.state import PLAYER_ORG_ID, Organisation
    from plaza.sim.supply_state import Supply
    from plaza.sim.territory_state import Territory

    rivals = state.sub(Rivals)
    rows = [r for r in rivals.history if r.year != year]
    org = state.sub(Organisation)
    player_products = tuple(sorted({s.product for s in state.sub(Supply).sites}))
    rows.append(
        HistoryRow(
            org_id=PLAYER_ORG_ID,
            year=year,
            name=org.name,
            plazas=len(state.sub(Territory).held_ids()),
            members_band=members_band(len(state.sub(Members).active_ids(PLAYER_ORG_ID))),
            products=player_products,
        )
    )
    for r in rivals.rivals:
        if not r.active and r.collapsed_turn < state.turn - 12:
            continue
        rows.append(
            HistoryRow(
                org_id=r.id,
                year=year,
                name=r.name,
                plazas=len(r.held_ids()),
                members_band=members_band(r.members),
                products=tuple(p for p, _ in r.capacity),
            )
        )
    rows.sort(key=lambda h: (h.year, h.org_id))
    return state.with_sub(replace(rivals, history=tuple(rows)))
