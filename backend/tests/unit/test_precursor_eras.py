"""PL-M12: precursor eras and substitution (ADR PL-0022; brief sub-tasks 1-4).

The timeline and its dates, the names the game may show, a control's landing (terms, suppliers
that leave, the site that moves), the suppliers that join, the families' research and opening,
the lead for the player and for a rival, and rivals' monthly start on row 45."""

from __future__ import annotations

import re
import shutil
from dataclasses import replace
from pathlib import Path

import pytest
from simcore.kernel.errors import InvalidDataError
from simcore.kernel.ledger import LedgerEntry, LedgerLine, account_balance, apply_entries
from simcore.state import CoreState, state_digest

from plaza.loader import load_game_data
from plaza.sim.books import DIRTY, DIRTY_CASH, chart
from plaza.sim.data_models import GameData
from plaza.sim.errors import SupplyRuleError
from plaza.sim.heat import _tracking
from plaza.sim.precursors.explain import explain_era, explain_lead
from plaza.sim.precursors.month import GONE_TURN, joining, land_controls
from plaza.sim.precursors.race import (
    first_through,
    lead_bp,
    newly_first,
    rival_family,
    rival_start,
    rival_terms,
    squeeze,
)
from plaza.sim.precursors.timeline import era_now, opens_ym, shown_name, timeline, ym_of
from plaza.sim.precursors.views import race_view
from plaza.sim.research.projects import can_start, family_open
from plaza.sim.research.state import Known, Project, Research
from plaza.sim.research.views import research_view
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.supply import delivery_chance_bp, ensure_suppliers, unit_cost_cents
from plaza.sim.supply_state import PRECURSOR_SLOT, Site, Supply
from plaza.sim.supply_views import explain_output, supply_chain_view
from tests.conftest import DATA_DIR
from tests.support import Game, started, with_eras

ERA_2 = "fentanyl_era_2"
NODE_2 = "family_fentanyl_era_2"


def turn_of(year: int, month: int) -> int:
    return (year - 2006) * 12 + month - 1


def at(state: CoreState, year: int, month: int) -> CoreState:
    return replace(state, turn=turn_of(year, month))


def joined(data: GameData, year: int, month: int, seed: int = 7) -> CoreState:
    """A new game moved to a month, its suppliers brought up to date."""
    return ensure_suppliers(at(started(data, seed), year, month), rng_factory(seed), data)


def fentanyl_site(state: CoreState, supplier_id: int, family: str = "synthetic_opioid_era") -> Site:
    (start,) = state.sub(Supply).sites
    return replace(
        start,
        id=9,
        kind="small_lab",
        tier="small_lab",
        product="fentanyl",
        family=family,
        suppliers=((PRECURSOR_SLOT, supplier_id),),
    )


def knowing(state: CoreState, org: int, node: str, turn: int, rival: bool = False) -> CoreState:
    return state.with_sub(state.sub(Research).with_known(Known(org, node, turn), rival))


# --- the timeline -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("family", "research", "opens"),
    [
        ("fentanyl_era_2", (2017, 3), (2019, 10)),
        ("fentanyl_era_3", (2022, 3), (2024, 11)),
        ("fentanyl_era_4", (2024, 3), (2026, 12)),
        ("meth_era_3", (2019, 3), (2021, 11)),
        ("meth_era_4", (2020, 3), (2022, 11)),
        ("meth_era_5", (2024, 3), (2026, 12)),
    ],
)
def test_the_dated_families_follow_their_controls(
    data: GameData, family: str, research: tuple[int, int], opens: tuple[int, int]
) -> None:
    window = timeline(at(started(data), 2016, 1), data).windows[family]
    assert (window.research_from, window.opens) == (research, opens)


def test_every_named_precursor_has_its_dossier_timeline_to_2025(data: GameData) -> None:
    line = timeline(at(started(data), 2025, 12), data)
    lands = {
        node: [(s.entry, s.kind, s.lands) for s in line.steps_of(node)]
        for node in ("npp", "meth_3b", "fentanyl_3a", "ephedrine", "opium_poppy")
    }
    assert lands["npp"][0] == ("un_fentanyl_precursors_2017", "listing", (2017, 10))
    assert lands["meth_3b"][0] == ("un_meth_precursor_2020", "listing", (2020, 11))
    assert lands["fentanyl_3a"][:2] == [
        ("un_precursor_family_2024", "listing", (2024, 12)),
        ("cn_domestic_listing_2025", "tightening", (2025, 7)),
    ]
    assert [k for _, k, _ in lands["ephedrine"]][:3] == ["shown"] * 3
    assert lands["opium_poppy"] == []  # its 1961 listing never changes
    for p in data.precursors.precursors:
        assert not any(s.generated for s in line.steps_of(p.key))


def test_a_control_on_listed_precursors_never_reaches_an_unlisted_one(data: GameData) -> None:
    line = timeline(at(started(data), 2025, 12), data)
    assert line.steps_of("fentanyl_4") == () and line.steps_of("meth_5") == ()
    may_2023 = {k for k in line.steps if any(s.lands == (2023, 5) for s in line.steps_of(k))}
    assert "meth_4" not in may_2023 and {"npp", "p2p", "meth_3a", "fentanyl_2a"} <= may_2023


@pytest.mark.parametrize("seed", range(1, 9))
def test_generated_controls_list_the_newest_group_and_prompt_the_next(
    data: GameData, seed: int
) -> None:
    state = at(started(data, seed), 2035, 12)
    line = timeline(state, data)
    made = {s.entry: (node, s) for node in line.steps for s in line.steps_of(node) if s.generated}
    assert made, "no generated control in forty years"
    prompted = sorted(
        (w for w in line.windows.values() if w.prompted_by == "generated" and w.research_from),
        key=lambda w: w.research_from or (0, 0),
    )
    for w in prompted:
        (entry,) = [s for _, s in made.values() if s.announced == w.research_from]
        index = entry.announced[0] * 12 + entry.announced[1] - 1
        assert entry.lands[0] * 12 + entry.lands[1] - 1 == index + 6
        assert w.opens is not None and w.opens[0] * 12 + w.opens[1] - 1 == index + 30
    for node in line.steps:
        kinds = [s.kind for s in line.steps_of(node) if s.generated]
        assert kinds.count("listing") <= 1


def test_the_calendar_is_not_read_before_the_generated_years(data: GameData) -> None:
    before = timeline(at(started(data, 1), 2025, 12), data)
    assert before is timeline(at(started(data, 2), 2025, 12), data)  # no seed in it
    assert timeline(at(started(data, 1), 2026, 1), data) is not before


# --- names (ADR PL-0008) ----------------------------------------------------------------------


REAL_NAMES = {
    "fentanyl_2a": ("Norfentanyl", (2022, 3)),
    "fentanyl_2b": ("4-AP", (2022, 3)),
    "fentanyl_2c": ("1-boc-4-AP", (2022, 3)),
    "fentanyl_3a": ("4-Piperidone", (2024, 3)),
    "fentanyl_3b": ("1-boc-4-piperidone", (2024, 3)),
    "meth_3a": ("APAA", (2019, 3)),
    "meth_3b": ("MAPA", (2020, 3)),
}


@pytest.mark.parametrize("node", sorted(REAL_NAMES))
def test_a_precursor_is_named_only_from_its_listing(data: GameData, node: str) -> None:
    name, (year, month) = REAL_NAMES[node]
    state = started(data)
    listed, before = at(state, year, month), replace(state, turn=turn_of(year, month) - 1)
    assert shown_name(data, timeline(listed, data), node, (year, month)) == name
    shown = shown_name(data, timeline(before, data), node, ym_of(before))
    assert shown.startswith("Unlisted ")
    for s, want in ((before, False), (listed, True)):
        view = supply_chain_view(s, data)
        names = {n.name for n in view.nodes}
        assert (name in names) is want
        found = [n for n in view.nodes if n.key == node]
        assert all((n.control_list is not None) is want for n in found)


def test_the_data_names_no_precursor_the_dossier_does_not(data: GameData) -> None:
    for naming in data.precursor_eras.nodes:
        node = data.precursors.by_key(naming.node)
        assert node is not None and node.substitutes == ()
        assert re.fullmatch(r"Unlisted (fentanyl|methamphetamine) precursor \d+", naming.unlisted)
        assert re.fullmatch(r"(fentanyl|meth)_\d[a-c]?", node.key)  # a key reaches the API
        generic = node.name.startswith(("Fentanyl precursors", "Methamphetamine precursors"))
        assert generic or node.name == "Precursors listed in 2024" or node.key in REAL_NAMES
    for row in data.precursor_eras.families:
        family = data.process_families.by_key(row.family)
        assert family is not None
        assert re.fullmatch(r"(Fentanyl|Methamphetamine): \w+ precursor era", family.name)
        assert family.era == "The era that follows a further round of precursor controls"
        node = data.research.founding_family(row.family)
        assert node is not None and node.summary == (
            "Opens this process family for its product; may be researched before it opens to all"
        )


def test_generated_listings_stay_generic(data: GameData) -> None:
    for seed in range(1, 6):
        state = at(started(data, seed), 2035, 12)
        line = timeline(state, data)
        for node in ("fentanyl_4", "meth_5"):
            name = shown_name(data, line, node, (2035, 12))
            assert name.startswith("Unlisted ") or re.fullmatch(
                r"Precursors listed in 20\d\d, generated", name
            )


# --- a control lands --------------------------------------------------------------------------


def test_terms_rise_when_a_control_lands_and_the_engine_reads_them(data: GameData) -> None:
    before, after = joined(data, 2017, 9), joined(data, 2017, 10)
    supplier = next(s for s in after.sub(Supply).suppliers if s.node == "npp")
    old, new = era_now(before, data), era_now(after, data)
    assert old.terms("npp").cost_bp == 10_000 and new.terms("npp").cost_bp == 15_000
    assert new.terms("npp").risk_bp == old.terms("npp").risk_bp + 3_000
    family = "synthetic_opioid_era"
    base = unit_cost_cents(data, supplier, family)
    assert unit_cost_cents(data, supplier, family, now=old) == base
    dearer = unit_cost_cents(data, supplier, family, now=new)
    assert 0 <= dearer - base * 3 // 2 <= 1  # each price rounds down once
    assert delivery_chance_bp(data, supplier, old) == delivery_chance_bp(data, supplier)
    assert delivery_chance_bp(data, supplier, new) < delivery_chance_bp(data, supplier)
    supply = after.sub(Supply)
    assert (
        _tracking(data, supply, supplier.id, new) == _tracking(data, supply, supplier.id, old) + 1
    )


def test_suppliers_leave_by_seed_and_one_always_stays(data: GameData) -> None:
    left_any = stayed_any = False
    for seed in range(1, 21):
        state = joined(data, 2017, 10, seed)
        now = era_now(state, data)
        out, logs = land_controls(state, rng_factory(seed), data, now)
        again, _ = land_controls(state, rng_factory(seed), data, now)
        assert state_digest(out) == state_digest(again)
        for node in ("npp", "anpp"):
            rows = [s for s in out.sub(Supply).suppliers if s.node == node]
            trading = [s for s in rows if s.available_turn <= state.turn]
            assert trading, (seed, node)
            left_any |= len(trading) < len(rows)
            stayed_any |= len(trading) > 1
        assert sum(x.template == "control_landed" for x in logs) == 2
    assert left_any and stayed_any


def test_every_supplier_drawing_to_leave_still_leaves_one(data: GameData) -> None:
    listing = data.balance.eras.listing.model_copy(update={"drop_bp": 10_000})
    sure = with_eras(data, listing=listing)
    state = joined(sure, 2017, 10)
    out, _ = land_controls(state, rng_factory(7), sure, era_now(state, sure))
    for node in ("npp", "anpp"):
        rows = [s for s in out.sub(Supply).suppliers if s.node == node]
        assert [s.available_turn <= state.turn for s in rows] == [True] + [False] * (len(rows) - 1)


def test_a_site_whose_supplier_leaves_moves_to_the_next(data: GameData) -> None:
    listing = data.balance.eras.listing.model_copy(update={"drop_bp": 10_000})
    sure = with_eras(data, listing=listing)
    state = joined(sure, 2017, 10)
    supply = state.sub(Supply)
    npp = [s.id for s in supply.suppliers if s.node == "npp"]
    assert len(npp) > 1
    state = state.with_sub(supply.put_site(fentanyl_site(state, npp[-1])))
    out, logs = land_controls(state, rng_factory(7), sure, era_now(state, sure))
    after = out.sub(Supply)
    site, gone = after.site(9), after.supplier(npp[-1])
    assert gone is not None and gone.available_turn == GONE_TURN
    assert site is not None and site.supplier_for(PRECURSOR_SLOT) == npp[0]
    assert [x.link_id for x in logs if x.template == "site_supplier_moved"] == [9]


def test_nothing_lands_nothing_changes_or_draws(data: GameData) -> None:
    state = joined(data, 2018, 6)
    out, logs = land_controls(state, None, data, era_now(state, data))  # type: ignore[arg-type]
    assert out is state and logs == ()


# --- suppliers join ----------------------------------------------------------------------------


def test_new_suppliers_join_with_their_family_and_move_no_earlier_one(data: GameData) -> None:
    first = started(data).sub(Supply).suppliers
    state = at(started(data), 2017, 2)
    assert joining(state, data, {s.node for s in first}) == {}
    state = joined(data, 2017, 3)
    now = state.sub(Supply).suppliers
    assert now[: len(first)] == first
    new = now[len(first) :]
    assert {s.node for s in new} == {"fentanyl_2a", "fentanyl_2b", "fentanyl_2c"}
    assert {s.available_turn for s in new} == {state.turn}
    later = ensure_suppliers(at(state, 2024, 3), rng_factory(7), data).sub(Supply).suppliers
    ids = [s.id for s in later]
    assert ids == sorted(set(ids)) and set(now) <= set(later)
    whole = ensure_suppliers(at(started(data), 2024, 3), rng_factory(7), data).sub(Supply)
    assert [(s.id, s.name, s.node, s.price_bp) for s in whole.suppliers] == [
        (s.id, s.name, s.node, s.price_bp) for s in later
    ]  # the same suppliers whether they join one era at a time or all at once


# --- research, opening and the lead ----------------------------------------------------------


def test_a_family_opens_early_by_research_and_to_all_on_its_date(data: GameData) -> None:
    node = data.research.by_key(NODE_2)
    assert node is not None
    state = started(data)
    early = at(state, 2017, 2)
    refused = can_start(early, data, PLAYER_ORG_ID, node)
    assert not refused.ok and "2017" not in refused.reason  # the date is not given away
    assert can_start(at(state, 2017, 3), data, PLAYER_ORG_ID, node).ok
    assert not family_open(at(state, 2019, 9), data, ERA_2)
    assert family_open(at(state, 2019, 10), data, ERA_2)
    done = knowing(at(state, 2018, 1), PLAYER_ORG_ID, NODE_2, turn_of(2017, 12))
    assert family_open(done, data, ERA_2)
    assert opens_ym(at(state, 2025, 12), data, "fentanyl_era_5") is None


def test_an_unprompted_family_is_shown_nowhere(data: GameData) -> None:
    state = at(started(data), 2017, 2)
    assert not any(f.key == ERA_2 for f in supply_chain_view(state, data).families)
    keys = {n.key for b in research_view(state, data).branches for n in b.nodes}
    assert NODE_2 not in keys and race_view(state, data, era_now(state, data)) == ()
    with pytest.raises(SupplyRuleError):
        explain_era(state, data, "fentanyl_2a")
    keys = {n.key for b in research_view(at(state, 2017, 3), data).branches for n in b.nodes}
    assert NODE_2 in keys and "family_fentanyl_era_3" not in keys


def test_the_first_through_leads_for_two_years_or_until_it_opens(data: GameData) -> None:
    done = turn_of(2017, 11)
    state = knowing(started(data), PLAYER_ORG_ID, NODE_2, done)
    lead = 10_000 + data.balance.eras.lead_output_bp
    assert lead_bp(replace(state, turn=done), data, PLAYER_ORG_ID, ERA_2) == 10_000
    assert lead_bp(replace(state, turn=done + 1), data, PLAYER_ORG_ID, ERA_2) == lead
    assert lead_bp(at(state, 2019, 9), data, PLAYER_ORG_ID, ERA_2) == lead
    assert lead_bp(at(state, 2019, 10), data, PLAYER_ORG_ID, ERA_2) == 10_000  # open to all
    quick = with_eras(data, lead_months=6)
    assert lead_bp(replace(state, turn=done + 6), quick, PLAYER_ORG_ID, ERA_2) == lead
    assert lead_bp(replace(state, turn=done + 7), quick, PLAYER_ORG_ID, ERA_2) == 10_000
    total = explain_lead(at(state, 2018, 1), data, ERA_2)
    assert total.total == lead == sum(x.value for x in total.lines)


def test_a_rival_first_takes_the_lead_from_the_player(data: GameData) -> None:
    g = Game(data)
    g.advance(1)
    rival = g.state.sub(Rivals).active()[0]
    state = knowing(g.state, rival.id, NODE_2, turn_of(2017, 11), rival=True)
    state = at(knowing(state, PLAYER_ORG_ID, NODE_2, turn_of(2017, 12)), 2018, 6)
    first = first_through(state, data, ERA_2)
    assert first is not None and first.org_id == rival.id
    assert lead_bp(state, data, PLAYER_ORG_ID, ERA_2) == 10_000
    assert lead_bp(state, data, rival.id, ERA_2) == 12_000
    (race,) = race_view(state, data, era_now(state, data))
    row = next(r for r in race.rows if r.family == ERA_2)
    assert row.first is not None and row.first.name == rival.name and not row.first.you
    now = era_now(state, data)
    family = rival_family(state, data, rival.id, "fentanyl")
    assert family is not None and family.key == ERA_2
    assert rival_terms(state, data, now, rival.id, "fentanyl") == (12_000, 10_000)
    others = [r for r in g.state.sub(Rivals).active() if r.id != rival.id]
    output, cost = rival_terms(state, data, now, others[0].id, "fentanyl")
    assert output < 10_000 < cost  # still in the squeezed family
    gone = state.with_sub(state.sub(Research).without_org(rival.id))
    first = first_through(gone, data, ERA_2)
    assert first is not None and first.org_id == PLAYER_ORG_ID


def test_newly_first_reports_the_month_of_completion_only(data: GameData) -> None:
    state = knowing(at(started(data), 2017, 11), PLAYER_ORG_ID, NODE_2, turn_of(2017, 11))
    ((org, family),) = newly_first(state, data)
    assert org == PLAYER_ORG_ID and family.key == ERA_2
    assert newly_first(at(state, 2017, 12), data) == []
    late = knowing(at(started(data), 2019, 10), PLAYER_ORG_ID, NODE_2, turn_of(2019, 10))
    assert newly_first(late, data) == []  # it opened to everyone that month


def test_the_player_who_leads_makes_more(data: GameData) -> None:
    """One month's production with and without the lead: the same site, supply and draws."""
    from plaza.sim.structure import org_view
    from plaza.sim.supply import default_suppliers, production_month

    state = joined(data, 2018, 1)
    supply = state.sub(Supply)
    (start,) = supply.sites
    site = replace(
        start, kind="small_lab", tier="small_lab", product="fentanyl", family=ERA_2,
        suppliers=default_suppliers(data, supply, "fentanyl", ERA_2, state.turn),
    )  # fmt: skip
    state = state.with_sub(supply.put_site(site))
    done = turn_of(2017, 12)
    lead = knowing(state, PLAYER_ORG_ID, NODE_2, done)
    other = knowing(lead, 99, NODE_2, done - 1, rival=True)
    made = []
    for s in (lead, other):
        out_state = production_month(s, rng_factory(7), data, org_view(s)).state
        out = out_state.sub(Supply).site(1)
        assert out is not None
        made.append(out.last_output_lots)
        after = replace(out_state, turn=s.turn + 1)
        lines = {x.label: x.value for x in explain_output(after, data, 1).lines}
        assert lines.get("First through") == (12_000 if s is lead else None)
        # the lots are explained by the month they were made in, though the lead has since ended
        ended = replace(out_state, turn=turn_of(2020, 1))
        assert explain_output(ended, data, 1).lines == explain_output(after, data, 1).lines
    assert made[0] > made[1] > 0


# --- rivals ------------------------------------------------------------------------------------


def _rich(g: Game) -> None:
    """Every live rival given $1,000,000 of dirty cash."""
    for rival in g.state.sub(Rivals).active():
        lines = (LedgerLine(DIRTY_CASH, 10**8), LedgerLine("D4000_sales", -(10**8)))
        entry = LedgerEntry(g.state.turn, rival.id, "Test cash", lines, book=DIRTY)
        g.balances = apply_entries(g.balances, [entry], chart(g.data))


def test_a_rival_starts_a_substitution_by_chance_and_only_with_its_cost(data: GameData) -> None:
    g = Game(data)
    g.advance(1)
    state = at(g.state, 2017, 6)
    makers = [r for r in state.sub(Rivals).active() if r.capacity_of("fentanyl") > 0]
    node = data.research.by_key(NODE_2)
    assert makers and node is not None
    cost = node.project_cost()[0]
    rival = makers[0]
    starts = [rival_start(state, rng_factory(seed), data, rival, cost) for seed in range(400)]
    share = sum(n is not None for n in starts) / len(starts)
    assert 0.13 < share < 0.27  # eras.rival_start_bp, 20%
    assert {n.key for n in starts if n} == {NODE_2}
    assert starts[:20] == [
        rival_start(state, rng_factory(seed), data, rival, cost) for seed in range(20)
    ]
    sure = with_eras(data, rival_start_bp=10_000)
    assert rival_start(state, rng_factory(1), sure, rival, cost) == node
    assert rival_start(state, None, sure, rival, cost - 1) is None  # type: ignore[arg-type]
    busy = state.with_sub(
        state.sub(Research).with_project(Project(rival.id, "yield_1", "production", 0), rival=True)
    )
    assert rival_start(busy, None, sure, rival, cost) is None  # type: ignore[arg-type]
    none = next((r for r in state.sub(Rivals).active() if r.capacity_of("fentanyl") <= 0), None)
    if none is not None:
        assert rival_start(state, None, sure, none, cost) is None  # type: ignore[arg-type]
    early = at(state, 2017, 2)
    assert rival_start(early, None, sure, rival, cost) is None  # type: ignore[arg-type]


def test_rivals_race_and_the_first_is_world_news(data: GameData) -> None:
    sure = with_eras(data, rival_start_bp=10_000)
    g = Game(sure)
    g.advance(1)
    # the game as it stands, moved to the month before the first listing is announced
    g.state = ensure_suppliers(at(g.state, 2017, 3), g.rng, sure)
    _rich(g)
    g.advance(1)
    projects = [p for p in g.state.sub(Research).rival_projects if p.node == NODE_2]
    assert projects and {p.started_turn for p in projects} == {turn_of(2017, 3)}
    for _ in range(14):
        _rich(g)
        g.advance(1)
        if any(k.node == NODE_2 for k in g.state.sub(Research).rival_known):
            break
    first = first_through(g.state, sure, ERA_2)
    assert first is not None and first.org_id != PLAYER_ORG_ID
    news = [m for m in g.state.sub(Rivals).news if "was first to work under" in m.line]
    assert [m.rival_id for m in news] == [first.org_id]
    paid = account_balance(g.balances, first.org_id, "D5980_research")
    assert paid >= data.research.by_key(NODE_2).project_cost()[0]  # type: ignore[union-attr]


def test_the_squeeze_reads_the_players_own_terms(data: GameData) -> None:
    family = data.process_families.by_key("synthetic_opioid_era")
    assert family is not None
    state = started(data)
    assert squeeze(data, era_now(at(state, 2017, 9), data), family).cost_bp == 10_000
    pressed = squeeze(data, era_now(at(state, 2017, 10), data), family)
    assert pressed.delivery_bp < 10_000 < pressed.cost_bp < 15_000  # other inputs cost the same


# --- Explain ------------------------------------------------------------------------------------


def test_explain_sums_to_the_terms(data: GameData) -> None:
    for year, month in ((2016, 12), (2019, 11), (2023, 6), (2025, 12), (2035, 12)):
        state = at(started(data), year, month)
        now = era_now(state, data)
        for p in data.precursors.precursors:
            if not now.line.in_trade(p.key, now.ym):
                continue
            cost, risk, tracking = explain_era(state, data, p.key)
            terms = now.terms(p.key)
            assert (cost.total, risk.total, tracking.total) == (
                terms.cost_cents, terms.risk_bp, terms.tracking,
            )  # fmt: skip
            for x in (cost, risk, tracking):
                assert sum(line.value for line in x.lines) == x.total


# --- the switch and invalid data ----------------------------------------------------------------


def test_switched_off_nothing_happens_after_2016(data: GameData) -> None:
    off = with_eras(data, enabled=False)
    state = at(started(off), 2030, 1)
    assert joining(state, off, {s.node for s in state.sub(Supply).suppliers}) == {}
    now = era_now(state, off)
    for p in off.precursors.precursors:
        assert now.terms(p.key).cost_bp == 10_000
    assert not family_open(state, off, ERA_2)
    assert race_view(state, off, now) == ()


@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        ("precursor_eras.yaml", "entry: un_meth_precursor_2020, step", "entry: nothing, step"),
        ("precursor_eras.yaml", "nodes: [npp, anpp]", "nodes: [npp, unknown]"),
        ("precursor_eras.yaml", "us_cmea_2006, step: shown", "us_cmea_2006, step: listing"),
        ("precursor_eras.yaml", "by: un_meth_precursor_2020", "by: un_ats_precursors_2019"),
        ("precursor_eras.yaml", "lands: [2026, 6]", "lands: [2025, 6]"),
        ("precursor_eras.yaml", "family: fentanyl_era_7, prompted", "family: p2p_era, prompted"),
        ("process_families.yaml", "available_from: [2019, 10]", "available_from: [2019, 11]"),
        ("process_families.yaml", "accepts: [meth_4]", "accepts: [meth_5]"),
        ("balance.yaml", "opens_months: 24", "opens_months: 25"),
        ("balance.yaml", "cost_cap_bp: 30000", "cost_cap_bp: 9000"),
    ],
)  # fmt: skip
def test_invalid_era_data_fails_at_load(tmp_path: Path, file: str, old: str, new: str) -> None:
    folder = tmp_path / "data"
    shutil.copytree(DATA_DIR, folder)
    text = (folder / file).read_text(encoding="utf-8")
    assert old in text
    (folder / file).write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(InvalidDataError):
        load_game_data(folder)
