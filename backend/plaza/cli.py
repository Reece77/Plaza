"""Headless commands: new-game, advance, inbox, answer, inspect, saves (after PT's CLI)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import typer
from simcore.events.effects import critical_open
from simcore.events.models import EventsState
from simcore.kernel.calendar import format_turn
from simcore.kernel.ledger import LedgerBalances, account_balance
from simcore.kernel.money import format_money
from simcore.state import CoreState

from plaza import loader
from plaza.api import presentation_routes
from plaza.api.events_routes import inbox_events
from plaza.config import get_settings
from plaza.db import saves
from plaza.events.service import Meter, write_month
from plaza.llm.kinds import adapter as llm_adapter
from plaza.llm.kinds import llm_settings
from plaza.presentation import starts
from plaza.presentation.data import presentation
from plaza.sim.agency_views import agency_abroad_view, agency_view, discovered_cases
from plaza.sim.books import cash
from plaza.sim.books_views import books_view
from plaza.sim.council_views import council_view
from plaza.sim.data_models import GameData
from plaza.sim.events_actions import AnswerEvent
from plaza.sim.events_describe import choice_lines
from plaza.sim.heat_views import heat_screen
from plaza.sim.imports_views import imports_view
from plaza.sim.leader.actions import ContinueDynasty, EndCampaign
from plaza.sim.leader.views import family_view, leader_view
from plaza.sim.logistics import CASH_AWAY
from plaza.sim.logistics_views import routes_view, shipments_view
from plaza.sim.member_views import morale_band
from plaza.sim.members import Members
from plaza.sim.org_views import organisation_view, seats_view
from plaza.sim.quality_views import harm_view, reputation_view
from plaza.sim.recruitment import Recruitment, monthly_payroll_cents
from plaza.sim.rivals_views import rivals_view
from plaza.sim.sitdowns.views import sitdowns_view
from plaza.sim.state import PLAYER_ORG_ID, Organisation, SaveInfo, is_active
from plaza.sim.supply import demand_series, unlocked, ym
from plaza.sim.supply_views import markets_view, sites_view, supply_chain_view
from plaza.sim.territory import pct
from plaza.sim.territory_views import territory_view

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.callback()
def _start() -> None:
    """Plaza's command line."""
    presentation_routes.startup_check()  # PL-M9d: a broken presentation file stops the start


@app.command("new-game")
def new_game_cmd(
    name: str = typer.Option(..., help="Save name (lower-case letters, digits, hyphens)"),
    org: str = typer.Option("The Organisation", help="The organisation's name"),
    leader: str = typer.Option("The Leader", help="The leader's name"),
    background: str = typer.Option("smuggler", help="smuggler, producer, enforcer, ..."),
    difficulty: str | None = typer.Option(None, help="lieutenant, boss or kingpin"),
    ironman: bool = typer.Option(False, help="One save; capture or death is final"),
    seed: int | None = typer.Option(None, help="Master seed; random if omitted"),
    leader_age: int | None = typer.Option(None, help="The leader's age, 28-45; 35 if omitted"),
    start: str | None = typer.Option(
        None, help="A scenario start (network_2010, organisation_2013); standard if omitted"
    ),
    guide: bool | None = typer.Option(
        None, "--guide/--no-guide", help="The guided first year; on for a profile's first game"
    ),
    lean: str = typer.Option("", help="PL-M18: feared, respected, reckless or discreet"),
    family: str = typer.Option("none", help="PL-M18: none, partner or partner_children"),
    dynasty: bool = typer.Option(False, help="PL-M18: play on to December 2065"),
) -> None:
    folder = get_settings().resolved_save_dir()
    if start is None:
        saves.create_save(
            folder,
            name,
            org_name=org,
            leader_name=leader,
            background=background,
            difficulty=difficulty,
            ironman=ironman,
            data=loader.game_data(),
            seed=seed,
            leader_age=leader_age,
            lean=lean,
            family=family,
            dynasty=dynasty,
        )
    else:
        _build_start(
            folder,
            name,
            start,
            starts.NewGameArgs(org, leader, background, difficulty, ironman, leader_age),
            seed,
        )
    path = saves.open_save(folder, name)
    presentation_routes.record_new_game(path, name, guide)  # PL-M9d
    state, _ = saves.read_state(path)
    typer.echo(f"Created {name}: {org}, {format_turn(state.turn, state.meta.start_ym)}")


def _build_start(
    folder: Path, name: str, start_id: str, args: starts.NewGameArgs, seed: int | None
) -> None:
    """PL-M9d: build a scenario start through the save path, printing each year."""
    start = presentation().start(start_id)
    if start is None:
        raise typer.BadParameter(f"unknown start {start_id!r}")

    def progress(month: int, months: int, used: int) -> None:
        if month % 12 == 0 or month == months:
            typer.echo(f"  seed {used}: month {month} of {months}")

    built = starts.build(folder, name, start, args, loader.game_data(), seed, progress)
    tried = ", ".join(map(str, built.seeds_tried))
    typer.echo(f"Built {start.name} on seed {built.seed_used} (tried {tried})")


@app.command()
def advance(
    save: str = typer.Option(...),
    turns: int = typer.Option(1, min=1),
    auto_events: bool = typer.Option(
        False, help="Answer a critical event with its first choice instead of stopping"
    ),
) -> None:
    folder = get_settings().resolved_save_dir()
    path = saves.open_save(folder, save)
    data = loader.game_data()
    played = 0
    for _ in range(turns):
        state, _ = saves.read_state(path)
        if not is_active(state):
            break
        waiting = critical_open(state.sub(EventsState), PLAYER_ORG_ID)  # PL-M8
        if waiting and not auto_events:
            e = waiting[0]
            typer.echo(f"Stopped: answer event {e.id} first: {e.title}")
            for c in e.choices:
                typer.echo(f"  {c.key}. {c.label}")
            typer.echo("  (plaza answer --save ... --event ID --choice KEY, or --auto-events)")
            break
        saves.run_turn(path, data)
        write_month(path, data, llm_adapter(), Meter(llm_settings(folder), folder))  # PL-M8
        played += 1
    for got in presentation_routes.earned_now(path, save):  # PL-M9d
        typer.echo(f"Achievement: {got.title}")
    state, _ = saves.read_state(path)
    shown = state.turn - 1 if not is_active(state) else state.turn
    typer.echo(
        f"{save}: {played} turn(s) played; {format_turn(shown, state.meta.start_ym)}"
        f" ({state.meta.status})"
    )
    if leader_view(state, data, {}).at_end:  # PL-M18: the choice at the campaign's end
        typer.echo(
            "Campaign complete: continue as a dynasty to December 2065 "
            f"(plaza dynasty --save {save}) or end it (plaza end-campaign --save {save})."
        )


@app.command()
def inbox(save: str = typer.Option(...)) -> None:
    """PL-M8: this month's events and their responses."""
    path = saves.open_save(get_settings().resolved_save_dir(), save)
    state, _ = saves.read_state(path)
    data = loader.data_for(state)
    events = inbox_events(state)
    typer.echo(f"Inbox, {format_turn(state.turn, state.meta.start_ym)}: {len(events)} event(s)")
    for e in events:
        typer.echo(f"[{e.id}] {e.severity} ({e.status}): {e.title}")
        typer.echo(f"    {e.body}")
        for c in e.choices:
            mark = " *" if e.chosen == c.key else ""
            lines = "; ".join(choice_lines(state, data, e, c))
            typer.echo(f"    {c.key}. {c.label}{mark}: {lines}")


@app.command()
def answer(
    save: str = typer.Option(...),
    event: int = typer.Option(..., help="The event's id (plaza inbox)"),
    choice: str = typer.Option(..., help="The choice's key: A, B or C"),
) -> None:
    """PL-M8: answer an open event at once."""
    path = saves.open_save(get_settings().resolved_save_dir(), save)
    out = saves.run_action(path, loader.game_data(), AnswerEvent(event, choice.upper()))
    done = out.state.sub(EventsState).event(event)
    label = "" if done is None or done.chosen is None else done.choice(done.chosen)
    typer.echo(f"Answered event {event}: {getattr(label, 'label', choice)}")
    for got in presentation_routes.earned_now(path, save):  # PL-M9d
        typer.echo(f"Achievement: {got.title}")


@app.command()
def inspect(save: str = typer.Option(...)) -> None:
    path = saves.open_save(get_settings().resolved_save_dir(), save)
    state, balances = saves.read_state(path)
    org, info = state.sub(Organisation), state.sub(SaveInfo)
    dirty, clean = cash(balances, org.id)
    typer.echo(f"{org.name}, led by {org.leader_name} ({org.background}, {info.difficulty})")
    shown = state.turn if is_active(state) else (info.ended_turn or state.turn)
    typer.echo(f"Date: {format_turn(shown, state.meta.start_ym)} (turn {shown})")
    typer.echo(f"Dirty cash: {format_money(dirty)}")
    typer.echo(f"Clean cash: {format_money(clean)}")
    members = state.sub(Members)
    roles = loader.data_for(state).roles
    counts = Counter(p.role for p in members.people if p.id in set(members.active_ids(org.id)))
    by_role = ", ".join(f"{roles.role(k).label} {n}" for k, n in sorted(counts.items()))
    typer.echo(f"Members: {sum(counts.values())} ({by_role})")
    data = loader.data_for(state)
    rec = state.sub(Recruitment)
    active = set(members.active_ids(org.id))
    bands = Counter(
        morale_band(ps.morale, data) for ps in rec.person_states if ps.person_id in active
    )
    shown_bands = ", ".join(f"{b} {n}" for b, n in sorted(bands.items()) if b is not None)
    typer.echo(f"Payroll: {format_money(monthly_payroll_cents(state, org.id))} a month")
    typer.echo(f"Morale: {shown_bands or 'none'}")
    _structure(state)
    _territory(state)
    _supply(state)
    _books(state, balances)
    _logistics(state, balances)  # PL-M3c
    _council(state)
    _heat(state, balances)  # PL-M5a
    _agency(state)  # PL-M5b
    _quality(state)  # PL-M7d
    _influence(state)  # PL-M16
    _world(state)  # PL-M14
    _sitdowns(state)  # PL-M15
    typer.echo(f"Status: {state.meta.status}")


def _sitdowns(state: CoreState) -> None:
    """The open sit-down and the agreements that run (PL-M15); nothing if there are none."""
    v = sitdowns_view(state, loader.data_for(state))
    if v.current is not None:
        c = v.current
        typer.echo(f"Sit-down with {c.name}: {c.about_label.lower()}, round {c.round_no}")
    for t in v.terms:
        until = f"until {t.until_label}" if t.until_label else "until the vote"
        typer.echo(f"Agreed with {t.name}: {t.text.lower()}, {until}")


def _agency(state: CoreState) -> None:
    """The agency and the discovered cases by band and range (PL-M5b)."""
    data = loader.data_for(state)
    v = agency_view(state, data)
    caps = ", ".join(f"{c.label.lower()} {c.level}" for c in v.capabilities)
    typer.echo(f"Agency: budget {v.budget} ({v.budget_trend}); pressure {v.pressure}; {caps}")
    typer.echo(f"Agency warnings: {len(v.warnings)}; era {v.era.lower()}")
    office = agency_abroad_view(state, data)  # PL-M14b
    if office is not None:
        typer.echo(
            f"{office.name}: budget {office.budget} ({office.budget_trend});"
            f" pressure {office.pressure}; warnings {len(office.warnings)}"
        )
    for c in discovered_cases(state, data):
        if c.outcome is None:
            typer.echo(
                f"Case {c.id}: {c.subject}, {c.stage}, odds {c.odds_low_pct}-{c.odds_high_pct}%"
            )
    if v.custody:
        typer.echo("The leader is in custody")


def _influence(state: CoreState) -> None:
    """Each line of reach held or bought: level, target, cost and bands (PL-M16)."""
    from plaza.sim.influence_views import influence_view

    v = influence_view(state, loader.data_for(state))
    held = [(p, ln) for p in v.plazas for ln in p.lines if ln.level or ln.target or ln.cooling]
    if not held:
        return
    typer.echo(
        f"Reach: {len(held)} line(s), {format_money(v.monthly_cost_cents)} a month;"
        f" lost to exposure this year: {v.lost_this_year}"
    )
    for p, ln in held:
        cool = f"; lost until {ln.cooling_until}" if ln.cooling else ""
        typer.echo(
            f"  {ln.label} in {p.name}: level {ln.level} ({ln.level_label}), target {ln.target},"
            f" {format_money(ln.cost_cents)} a month; exposure {ln.exposure_band},"
            f" informant risk {ln.risk_band}{cool}"
        )


def _world(state: CoreState) -> None:
    """The world's regions (PL-M14): entered ones by holders, the rest as estimates."""
    from plaza.sim.corridors_views import world_view

    for r in world_view(state, loader.data_for(state)).regions:
        top = "no holder"
        if r.holders:
            h = r.holders[0]
            low, high = h.share_low_bp // 100, h.share_high_bp // 100
            top = f"{h.name} {low}%" if low == high else f"{h.name} about {low}-{high}%"
        traffic = "" if r.traffic is None else f"; traffic {r.traffic} (estimate)"
        typer.echo(
            f"Region: {r.name} ({r.status}; you hold {r.held} of {r.plazas}; {top}{traffic};"
            f" wars {r.wars})"
        )


def _quality(state: CoreState) -> None:
    """Cut and quality by band (PL-M7d): each traded product's cut and reputation, each
    market's harm."""
    data = loader.data_for(state)
    for market in sorted(data.markets.markets, key=lambda m: m.id):
        h = harm_view(state, data, market.key)
        typer.echo(f"Harm in {market.name}: {h.band} ({h.month})")
        for product in sorted(data.products.products, key=lambda p: p.id):
            if demand_series(market, product.key) is None or not unlocked(product, ym(state)):
                continue
            r = reputation_view(state, data, market.key, product.key)
            typer.echo(f"  {product.name}: cut {r.cut_level}; reputation {r.band} ({r.month})")


def _heat(state: CoreState, balances: LedgerBalances) -> None:
    """Heat by band (PL-M5a): the organisation, the press, and the records at each band."""
    v = heat_screen(state, loader.data_for(state), balances)
    typer.echo(
        f"Heat: organisation {v.organisation.band} ({v.organisation.month}); press {v.press.band}"
    )
    for label, rows in (("people", v.people), ("sites", v.sites), ("routes", v.routes)):
        counts: dict[str, int] = {}
        for r in rows:
            counts[r.band] = counts.get(r.band, 0) + 1
        shown = ", ".join(f"{n} {b}" for b, n in counts.items()) or "none"
        typer.echo(f"Heat, {label}: {shown}")


def _council(state: CoreState) -> None:
    """The council: members with confidence, the rule, the mandate, months low (PL-M6)."""
    v = council_view(state, loader.data_for(state))
    for m in v.members:
        seat = "seated" if m.seated else "no seat"
        conf = "you" if m.confidence is None else f"confidence {m.confidence:.0f}"
        typer.echo(f"Holder: {m.name} holds {m.plaza_name} ({seat}; {conf})")
    mean = "no seats" if v.mean_confidence is None else f"{v.mean_confidence:.0f}"
    typer.echo(
        f"Council: tribute {v.rate_bp / 100:.0f}%; mandate {v.mandate} claim(s),"
        f" {v.claims_this_year} made; mean confidence {mean};"
        f" {v.months_low} month(s) below {v.low_line:.0f}; you are the {v.standing}"
    )


def _books(state: CoreState, balances: LedgerBalances) -> None:
    """Fronts with capacity used, the leader's account, debt and pay owed (PL-M4)."""
    v = books_view(state, loader.data_for(state), balances, state.turn - 1)
    for f in v.fronts:
        frozen = ", frozen" if f.frozen else ""
        typer.echo(
            f"Front: {f.type_name} in {f.plaza_name} (planned {format_money(f.planned_cents)};"
            f" took {format_money(f.taken_cents)} of {format_money(f.ceiling_cents)};"
            f" exposure {f.exposure_band}{frozen})"
        )
    typer.echo(
        f"Laundered: {format_money(v.laundered_cents)} (capacity used"
        f" {v.capacity_used_bp / 100:.0f}%)"
    )
    typer.echo(f"Leader's account: {format_money(v.leader_account_cents)}")
    typer.echo(f"Debt: {format_money(v.debt_cents)}; pay owed: {format_money(v.pay_owed_cents)}")


def _structure(state: CoreState) -> None:
    """Units with leader and headcount, and the seat holders (PL-M2)."""
    data = loader.data_for(state)
    view = organisation_view(state, data)
    names = {p.person_id: p.name for p in view.people}
    if not view.units:
        typer.echo("Units: none (everyone reports to the leader)")
    for u in view.units:
        lead = names.get(u.leader_id, "no leader") if u.leader_id is not None else "no leader"
        level = f", {u.level}" if u.level else ""
        typer.echo(f"Unit: {u.kind_label} {u.name} ({lead}; {len(u.member_ids)} members{level})")
    for seat in seats_view(state, data):
        holder = seat.holder.name if seat.holder is not None else "vacant"
        typer.echo(f"Seat: {seat.label}: {holder}")
    typer.echo(f"Coordination: {view.coordination_bp / 100:.0f}%")


def _territory(state: CoreState) -> None:
    """Plazas held and claimed, with control, loyalty, yield and contested (PL-M3a)."""
    data = loader.data_for(state)
    names = {p.id: p.name for p in data.world.plazas}
    view = territory_view(state, data)
    ours = [v for v in view.plazas if v.holder == "player"]
    typer.echo(
        f"Plazas held: {sum(1 for v in ours if not v.claim)} (home {names[view.home_plaza_id]})"
    )
    for v in ours:
        status = "claim" if v.claim else ("contested" if v.contested else "held")
        typer.echo(
            f"Plaza: {names[v.plaza_id]} ({status}; control {pct(v.control_bp or 0)},"
            f" loyalty {pct(v.loyalty_bp or 0)}, tax {format_money(v.yield_cents)} a month)"
        )


def _supply(state: CoreState) -> None:
    """Sites with their last month, and last month's sales by product (PL-M3b)."""
    data = loader.data_for(state)
    view = sites_view(state, data)
    typer.echo(f"Sites: {len(view.sites)}")
    for s in view.sites:
        typer.echo(
            f"Site {s.id}: {s.product_name} in {s.plaza_name} ({s.tier_name}, {s.family_name};"
            f" crew {s.crew_label or 'none'}; {s.output_lots} lots at quality"
            f" {pct(s.quality_bp)}, {s.quality_tier})"
        )
    for market in markets_view(state, data):
        for p in market.products:
            if p.sold_lots or p.stock_lots:
                typer.echo(
                    f"Sales: {p.product_name} in {market.name}: {p.sold_lots} lots at"
                    f" {format_money(p.price_cents)} ({format_money(p.revenue_cents)});"
                    f" {p.stock_lots} lots in stock"
                )
    _eras(state, data)  # PL-M12


def _eras(state: CoreState, data: GameData) -> None:
    """Each precursor's era and terms, and each substitution's state (PL-M12)."""
    chain = supply_chain_view(state, data)
    for n in chain.nodes:
        if n.era is not None:
            typer.echo(
                f"Precursor: {n.name} ({n.era.era}; {format_money(n.cost_cents)} a unit, base"
                f" {format_money(n.era.base_cost_cents)}; scheduling risk"
                f" {pct(n.scheduling_risk_bp)}; tracking {n.tracking})"
            )
    for race in chain.race:
        for r in race.rows:
            first = f"; first through {r.first.name}, {r.first.date_label}" if r.first else ""
            typer.echo(
                f"Substitution: {r.name} ({r.state.replace('_', ' ')};"
                f" open to all {r.opens_label}{first})"
            )


def _logistics(state: CoreState, balances: Any) -> None:
    """Open routes, cargo in transit, cash away and this month's named results (PL-M3c)."""
    data = loader.data_for(state)
    for r in routes_view(state, data):
        if r.open:
            typer.echo(
                f"Route {r.id}: {r.name} ({r.method_name}; crew {r.crew_name or 'none'};"
                f" {r.last_lots} lots, {format_money(r.last_cash_cents)} cash home last month;"
                f" {r.transit_months} month{'' if r.transit_months == 1 else 's'} in transit)"
            )
    away = account_balance(balances, PLAYER_ORG_ID, CASH_AWAY)
    v = shipments_view(state, data, away)
    cargo = sum(c.lots for c in v.in_transit if c.kind == "cargo")
    typer.echo(
        f"In transit: {cargo} lots, {format_money(v.cash_in_transit_cents)} cash;"
        f" cash away from home {format_money(v.cash_away_cents)} (stage {v.stage})"
    )
    for res in v.results:
        if res.resolved_turn == state.turn - 1:
            typer.echo(f"Shipment {res.id} on {res.route_name}: {res.outcome.replace('_', ' ')}")
    _inspect_rivals(state, data)  # PL-M7a
    _inspect_imports(state, data)  # PL-M7c


def _inspect_imports(state: CoreState, data: GameData) -> None:
    """Producers' records and offers, imports in transit and import stock (PL-M7c)."""
    v = imports_view(state, data)
    if not v.enabled:
        return
    for p in v.producers:
        offer = (
            f"offers {p.offer.lots} lots at {format_money(p.offer.price_cents)}"
            if p.offer
            else "no offer"
        )
        word = "refuses" if p.refuses else offer
        typer.echo(
            f"Producer {p.id}: {p.name} ({p.region}); bought {p.lots_bought}, delivered"
            f" {p.lots_delivered}; late {p.months_late} months; owed"
            f" {format_money(p.owed_cents)}; {word}"
        )
    lots = sum(c.lots for c in v.in_transit)
    typer.echo(f"Imports in transit: {len(v.in_transit)} ({lots} lots)")
    for s in v.stock:
        typer.echo(f"Import stock at {s.plaza}: {s.lots} lots of {v.product_name}")


def _inspect_rivals(state: CoreState, data: GameData) -> None:
    """Each rival's bands and holdings (PL-M7a): what the Rivals screen shows."""
    names = {p.id: p.name for p in data.plazas.plazas}
    for r in rivals_view(state, data):
        held = ", ".join(names[i] for i in r.plazas) or "none"
        claims = f"; claims {', '.join(names[i] for i in r.claims)}" if r.claims else ""
        typer.echo(
            f"Rival {r.id}: {r.name} ({r.personality}; {r.status}; led by {r.leader};"
            f" {r.size_band}; strength {r.strength.low}-{r.strength.high}); holds {held}{claims}"
        )


# --- PL-M17: delegation ---------------------------------------------------------------------------


@app.command("automation")
def automation_cmd(save: str = typer.Option(...)) -> None:
    """Each area: who runs it, its limit and last month's work; the proposals waiting."""
    from plaza.api.automation_routes import automation_view

    folder = get_settings().resolved_save_dir()
    path = saves.open_save(folder, save)
    state, _ = saves.read_state(path)
    view = automation_view(state, loader.data_for(state), dict(saves.snapshots(path)))
    for a in view.areas:
        if a.owner is not None:
            who = f"run by {a.owner.name} ({a.owner.role}, fit {a.owner.fit})"
            money = f"limit {format_money(a.limit_cents)}"
            typer.echo(
                f"{a.label}: {who}; {money}; {a.decisions_last_month} decision(s) last month;"
                f" {a.proposals_waiting} proposal(s) waiting"
            )
        elif a.status == "cannot":
            typer.echo(f"{a.label}: can't automate yet. {a.cannot_reason}")
        else:
            names = ", ".join(f"{c.name} ({c.id}, fit {c.fit})" for c in a.candidates)
            typer.echo(f"{a.label}: you run it. May own it: {names}")
    for p in view.proposals:
        typer.echo(
            f"Proposal {p.id} ({p.area_label}, {p.owner_name}; lapses {p.expires_label}):"
            f" {p.text} [{format_money(p.commitment_cents)}]"
        )


@app.command("automate")
def automate_cmd(
    save: str = typer.Option(...),
    area: str | None = typer.Option(None, help="production, logistics, laundering, ..."),
    owner: int | None = typer.Option(None, help="The member's id; 0 takes the area back"),
    limit: int | None = typer.Option(None, help="The money limit a decision, in dollars"),
    all_areas: bool = typer.Option(False, "--all", help="Automate every area"),
    approve: int | None = typer.Option(None, help="Approve this proposal"),
    decline: int | None = typer.Option(None, help="Decline this proposal"),
) -> None:
    """Give an area to an owner, set its limit, automate everything, or answer a proposal."""
    from plaza.sim.automation import actions as acts

    path = saves.open_save(get_settings().resolved_save_dir(), save)
    data = loader.game_data()
    todo: list[Any] = []
    if all_areas:
        todo.append(acts.AutomateAll())
    if area is not None and owner is not None:
        todo.append(acts.SetAreaOwner(area, None if owner == 0 else owner))
    if area is not None and limit is not None:
        todo.append(acts.SetAreaLimit(area, limit * 100))
    if approve is not None:
        todo.append(acts.AnswerProposal(approve, approve=True))
    if decline is not None:
        todo.append(acts.AnswerProposal(decline, approve=False))
    if not todo:
        raise typer.BadParameter("say what to do: --all, --area with --owner or --limit, ...")
    from simcore.kernel.errors import SimError

    from plaza.api.recruitment_api import render

    for action in todo:
        try:
            out = saves.run_action(path, data, action)
        except SimError as exc:
            typer.echo(f"Refused: {exc}")
            raise typer.Exit(1) from exc
        for item in out.log:
            text = render(item.template, dict(item.params))
            if text:
                typer.echo(text)
    typer.echo("Done.")


research_app = typer.Typer(no_args_is_help=False, add_completion=False)
app.add_typer(research_app, name="research", help="The research tree (PL-M11).")


@research_app.callback(invoke_without_command=True)
def research_cmd(ctx: typer.Context, save: str = typer.Option(...)) -> None:
    """Each branch: what is known, running and available; each project's progress."""
    ctx.obj = save
    if ctx.invoked_subcommand is not None:
        return
    from plaza.sim.research.projects import RESEARCH_ACCOUNT
    from plaza.sim.research.views import research_view

    path = saves.open_save(get_settings().resolved_save_dir(), save)
    state, balances = saves.read_state(path)
    spent = account_balance(balances, PLAYER_ORG_ID, RESEARCH_ACCOUNT)
    view = research_view(state, loader.data_for(state), spent)
    for b in view.branches:
        known = [n.name for n in b.nodes if n.status == "known" and n.kind == "research"]
        ready = [n.key for n in b.nodes if n.status == "available"]
        typer.echo(
            f"{b.label}: known {', '.join(known) or 'none'}; can start {', '.join(ready) or 'none'}"
        )
    for p in view.projects:
        who = p.researcher_name or "no researcher"
        state_word = "running" if p.active else "stopped"
        typer.echo(
            f"{p.name} ({p.branch}, {state_word}, {who}): {p.progress_tenths}/10 done,"
            f" {p.months_left_lo}-{p.months_left_hi} months left,"
            f" {format_money(p.paid_cents)} paid, {format_money(p.to_pay_cents)} to pay"
        )
    typer.echo(f"Spent on research: {format_money(view.spent_cents)}")


def _research_act(save: str, action: Any) -> None:
    from simcore.kernel.errors import SimError

    from plaza.api.recruitment_api import render

    path = saves.open_save(get_settings().resolved_save_dir(), save)
    try:
        out = saves.run_action(path, loader.game_data(), action)
    except SimError as exc:
        typer.echo(f"Refused: {exc}")
        raise typer.Exit(1) from exc
    for item in out.log:
        text = render(item.template, dict(item.params))
        if text:
            typer.echo(text)
    typer.echo("Done.")


@research_app.command("start")
def research_start_cmd(
    ctx: typer.Context,
    node: str = typer.Argument(..., help="The node's key, as `plaza research` lists it"),
    researcher: int | None = typer.Option(None, help="The member's id to research it"),
) -> None:
    """Start (or resume) a project."""
    from plaza.sim.research.actions import StartResearch

    _research_act(ctx.obj, StartResearch(node, researcher))


@research_app.command("stop")
def research_stop_cmd(ctx: typer.Context, branch: str = typer.Argument(...)) -> None:
    """Stop the branch's project; its progress is kept."""
    from plaza.sim.research.actions import StopResearch

    _research_act(ctx.obj, StopResearch(branch))


@app.command("holiday")
def holiday_cmd(
    save: str = typer.Option(...),
    until: str = typer.Option(..., help="The end month, YYYY-MM"),
    stop: str | None = typer.Option(None, help="Stop on events from: minor, major, critical"),
) -> None:
    """Continue until a date or an interruption (the same months as pressing Continue)."""
    from plaza.api import automation_routes as auto

    folder = get_settings().resolved_save_dir()
    path = saves.open_save(folder, save)
    data = loader.game_data()
    state, _ = saves.read_state(path)
    body = auto.HolidayIn(until=until, stop_severity=stop)
    auto.start_holiday(state, data, path, body)

    def one_month() -> None:
        saves.run_turn(path, data)
        write_month(path, data, llm_adapter(), Meter(llm_settings(folder), folder))

    while True:
        step = auto.step_holiday(path, data, one_month)
        typer.echo(f"Played {step.played_label}")
        if not step.go_on:
            typer.echo(f"Stopped: {step.reason_text}")
            if step.summary is not None:
                sm = step.summary
                typer.echo(
                    f"While you were away: {sm.months} month(s); dirty cash"
                    f" {format_money(sm.start.dirty_cents)} to {format_money(sm.end.dirty_cents)};"
                    f" members {sm.start.members} to {sm.end.members}; heat {sm.start.heat_band}"
                    f" to {sm.end.heat_band}; {sm.events_answered} event(s) answered for you;"
                    f" {sm.proposals} proposal(s); {sm.hires} hired, {sm.departures} left"
                )
            break


@app.command("saves")
def list_cmd() -> None:
    for s in saves.list_saves(get_settings().resolved_save_dir()):
        typer.echo(f"{s.slug}\t{s.org_name}\t{s.date_label}\t{s.status}")


if __name__ == "__main__":
    app()


# --- PL-M18: the leader, the family and the campaign's end -------------------------------------


@app.command("leader")
def leader_cmd(save: str = typer.Option(...)) -> None:
    """The leader: stress and its causes, energy, persona, lifestyle, protection, the account."""
    path = saves.open_save(get_settings().resolved_save_dir(), save)
    state, balances = saves.read_state(path)
    v = leader_view(state, loader.data_for(state), balances)
    burnt = " (burnt out)" if v.burnt_out else ""
    typer.echo(
        f"{v.name}, {v.age}: stress {v.stress}{burnt}; energy {v.energy_left}/{v.energy_budget}"
    )
    for p in v.stress_parts:
        typer.echo(f"  {p.label}: {p.points:+.1f}")
    known = v.known_as or "no one trait"
    typer.echo(
        f"Persona (known as {known}): " + ", ".join(f"{t.label} {t.value}" for t in v.traits)
    )
    account = format_money(v.account_cents)
    typer.echo(f"Lifestyle {v.lifestyle}; protection {v.protection}; account {account}")
    if v.warned:
        typer.echo("Warning: the leader is exposed (go to ground, raise protection, or carry on).")
    typer.echo(f"Campaign: {v.length}, to {v.last_month}")


@app.command("family")
def family_cmd(save: str = typer.Option(...)) -> None:
    """The family: the partner and relationship, adult heirs. Never a minor."""
    path = saves.open_save(get_settings().resolved_save_dir(), save)
    state, _ = saves.read_state(path)
    v = family_view(state, loader.data_for(state))
    typer.echo(f"Family: {v.setting_label}")
    if v.partner is not None:
        p = v.partner
        bond = f"relationship {p.relationship}, family time {v.family_time}"
        typer.echo(f"  Partner {p.name}, {p.age}: {bond}")
    for h in v.heirs:
        where = "member" if h.person_id else "not in the organisation"
        typer.echo(f"  Heir {h.name}, {h.age} ({where}): {h.readiness_label}")


@app.command("dynasty")
def dynasty_cmd(save: str = typer.Option(...)) -> None:
    """Continue as a dynasty, to December 2065 (before the end, or at it)."""
    path = saves.open_save(get_settings().resolved_save_dir(), save)
    saves.run_action(path, loader.game_data(), ContinueDynasty())
    typer.echo(f"{save}: the campaign runs to December 2065")


@app.command("end-campaign")
def end_campaign_cmd(save: str = typer.Option(...)) -> None:
    """End the campaign at its end."""
    path = saves.open_save(get_settings().resolved_save_dir(), save)
    saves.run_action(path, loader.game_data(), EndCampaign())
    typer.echo(f"{save}: the campaign is ended")
