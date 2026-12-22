"""Regions beyond the northern corridor (PL-M14; ADR PL-0015): their flows, how one is
entered, and what the rest of the game reads of them.

- **Unentered**: one `Flow` record. Each month (`flow_month`, stream row 47 `corridor`, key
  (region id,)) draws one number for the traffic index and one for each holder, a count fixed
  by the data, whatever happens elsewhere.
- **Trading**: the player has a route open through the region, or an import on its way to it.
  Nothing more is simulated: its plazas toll the cargo by the region's toll factor and traffic
  (`toll_factor_bp`), and its agency presence scales the seizure odds (`presence_bp`).
- **Entered**: the player's first claim or attack on a plaza of the region
  (`enter_for_claim`, before the claim itself is judged). The flow's holders become rivals
  with plazas, control and loyalty from their shares, and the region joins the live map. No
  draw but the organisations' own keyed ones (`org_gen`, the same as at New game). One-way.

`live_data` is the data a save runs on: every turn, action and view passes through it, so
`data.plazas` is v1's map until a region is entered.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

import numpy as np
from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem, inbox_item
from simcore.kernel.rng import RngFactory
from simcore.people.models import Familiarity, Person, RevealRecord, RevealState
from simcore.people.reveal import fam_key
from simcore.state import CoreState

from plaza.sim.abroad_state import Abroad
from plaza.sim.conflict_state import Conflict
from plaza.sim.corridors_data import BASE_REGION, BP, FlowTerms, Region
from plaza.sim.corridors_state import (
    PRODUCER_HOLDER,
    REGIONAL_HOLDER,
    Corridors,
    Flow,
    FlowHolder,
)
from plaza.sim.data_models import GameData
from plaza.sim.imports_state import Imports
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.rivals_gen import (
    PRODUCER_KEY,
    REGIONAL_KEY,
    regional_profile,
    regional_rival,
)
from plaza.sim.rivals_state import PRODUCER, REGIONAL, Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory_state import Territory

UNENTERED: Final = "unentered"
TRADING: Final = "trading"
ENTERED: Final = "entered"
UNKNOWN_PLACE: Final = 1.0  # tunable-exempt: familiarity with a place never worked (1-20)


def live_data(state: CoreState, data: GameData) -> GameData:
    """The data with this save's live map: the same object while no region is entered."""
    return data.live(state.sub(Corridors).entered_ids(), state.sub(Abroad).opened_ids())


def corridor_gen(rng: RngFactory, turn: int, key: int) -> np.random.Generator:
    """The one call site of row 47: an unentered region's month by its id, and key 0 for the
    January offers of alliance (`plaza.sim.corridor_politics`), which start after an entry."""
    return rng.stream(turn, "corridor", key)


# --- lookups ------------------------------------------------------------------------------------


def region_of(data: GameData, plaza_id: int) -> int:
    return data.regions.region_of.get(plaza_id, BASE_REGION)


def is_live(state: CoreState, region_id: int) -> bool:
    return region_id == BASE_REGION or region_id in state.sub(Corridors).entered_ids()


def flow_terms(data: GameData, region_id: int) -> FlowTerms | None:
    region = data.corridors.region(region_id)
    return None if region is None else region.flow


def region_status(state: CoreState, data: GameData, region_id: int) -> str:
    if is_live(state, region_id):
        return ENTERED
    return TRADING if region_id in trading_regions(state, data) else UNENTERED


def trading_regions(state: CoreState, data: GameData) -> frozenset[int]:
    """The regions not entered that the player's open routes or imports pass through."""
    by_key = {p.key: region_of(data, p.id) for p in data.world.plazas}
    found = {region_of(data, c.plaza_id) for c in state.sub(Imports).in_transit}
    found |= {region_of(data, s.plaza_id) for s in state.sub(Imports).stock}
    for r in state.sub(Logistics).routes:
        route = data.catalogue.route(r.route_id)
        found |= {by_key[k] for k in ([] if route is None else route.path)}
    return frozenset(r for r in found if not is_live(state, r))


def flow_toll_bp(state: CoreState, data: GameData, plaza_id: int) -> int | None:
    """The toll factor a plaza of an unentered region takes, times `logistics.toll_bp`; None
    for a plaza on the live map. It follows the region's traffic."""
    region_id = region_of(data, plaza_id)
    if is_live(state, region_id):
        return None
    terms, flow = flow_terms(data, region_id), state.sub(Corridors).flow(region_id)
    if terms is None:
        return None
    return terms.toll_factor_bp * (BP if flow is None else flow.traffic_bp) // BP


def presence_bp(state: CoreState, data: GameData, plaza_ids: tuple[int, ...]) -> int:
    """The agency's presence over a path: the mean of its plazas' regions', the northern
    corridor's being 10,000 (so a v1 route or lane reads exactly that)."""
    regions = [region_of(data, p) for p in plaza_ids]
    if all(r == BASE_REGION for r in regions):
        return BP
    year = turn_to_ym(state.turn, state.meta.start_ym)[0]
    total = 0
    for r in regions:
        terms = flow_terms(data, r)
        total += BP if terms is None else terms.presence.in_year(year)
    return total // len(regions)


def ally_toll_bp(state: CoreState, data: GameData, rival_id: int, factor_bp: int) -> int:
    """An ally's toll on the player's cargo, once a region is entered (v1's allies took the
    full toll, and v1's results hold until then)."""
    if not state.sub(Corridors).entered:
        return factor_bp
    if state.sub(Conflict).allied(PLAYER_ORG_ID, rival_id) is None:
        return factor_bp
    return factor_bp * data.balance.corridors.diplomacy.ally_toll_bp // BP


def traffic_income_cents(data: GameData, plaza_id: int) -> int:
    """A month's traffic income of a rival holding the plaza: none in the northern corridor,
    whose rivals live by their sales as in v1."""
    terms = flow_terms(data, region_of(data, plaza_id))
    return 0 if terms is None else terms.traffic_income_cents


# --- the flows ----------------------------------------------------------------------------------


def _regional_key(data: GameData, region: Region, n: int) -> int:
    """A region's n-th holder's index over all regions, in file order. A new region is
    appended to the file, so an index never moves."""
    before = 0
    for r in data.corridors.regions:
        if r.id == region.id:
            break
        before += 0 if r.flow is None else len(r.flow.holders)
    return before + n


def start_corridors(state: CoreState, rng: RngFactory, data: GameData) -> CoreState:
    """The flows of every region (New game, or the next month of a save made before PL-M14, or
    of one made before a region was added): holders' names from their own keyed draws, shares
    from the data. A no-op once every region has one or is entered."""
    corridors = state.sub(Corridors)
    entered = corridors.entered_ids()
    have = {f.region_id for f in corridors.flows} | entered | {BASE_REGION}
    missing = [r for r in data.corridors.regions if r.id not in have and r.flow is not None]
    if corridors.started and not missing:
        return state
    used = {r.name for r in state.sub(Rivals).rivals}
    producers = {p.id: p.name for p in state.sub(Imports).producers}
    used |= set(producers.values())
    used |= {h.name for f in corridors.flows for h in f.holders}
    flows = list(corridors.flows)
    for region in missing:
        assert region.flow is not None
        holders = []
        for n, h in enumerate(region.flow.holders):
            ordinal = _regional_key(data, region, n)
            size = data.rivals.size(h.size)
            key = REGIONAL_KEY + ordinal
            profile = regional_profile(rng, data, state.meta.start_turn, key, size, used)
            used.add(profile.name)
            holders.append(FlowHolder(REGIONAL_HOLDER, ordinal, profile.name, h.share_bp))
        for p in region.flow.producers:
            if p.producer_id in producers:
                name = producers[p.producer_id]
                holders.append(FlowHolder(PRODUCER_HOLDER, p.producer_id, name, p.share_bp))
        flows.append(Flow(region.id, tuple(holders)))
    flows.sort(key=lambda f: f.region_id)
    return state.with_sub(replace(corridors, flows=tuple(flows), started=True))


def base_share(terms: FlowTerms, holder: FlowHolder, index: int) -> int:
    if holder.kind == PRODUCER_HOLDER:
        return next(p.share_bp for p in terms.producers if p.producer_id == holder.ordinal)
    return terms.holders[index].share_bp


def flow_month(state: CoreState, rng: RngFactory, data: GameData) -> CoreState:
    """Every unentered region's month. Its draws are 1 + its holders in the data, always."""
    state = start_corridors(state, rng, data)
    corridors = state.sub(Corridors)
    bal = data.balance.corridors.flow
    flows = []
    for flow in corridors.flows:
        terms = flow_terms(data, flow.region_id)
        assert terms is not None
        gen = corridor_gen(rng, state.turn, flow.region_id)
        count = len(terms.holders) + len(terms.producers)
        u = [2 * float(gen.random()) - 1 for _ in range(1 + count)]
        lo, hi = bal.traffic_range_bp
        traffic = flow.traffic_bp + (BP - flow.traffic_bp) * bal.traffic_pull_bp // BP
        traffic = min(hi, max(lo, traffic + round(u[0] * bal.traffic_noise_bp)))
        shares = []
        for i, h in enumerate(flow.holders):
            share = h.share_bp + (base_share(terms, h, i) - h.share_bp) * bal.share_pull_bp // BP
            shares.append(max(bal.share_min_bp, share + round(u[1 + i] * bal.share_noise_bp)))
        total = sum(shares)
        if total > BP:
            shares = [s * BP // total for s in shares]
        holders = tuple(replace(h, share_bp=s) for h, s in zip(flow.holders, shares, strict=True))
        flows.append(replace(flow, traffic_bp=traffic, holders=holders))
    return state.with_sub(replace(corridors, flows=tuple(flows)))


# --- entry --------------------------------------------------------------------------------------


def ground(region: Region, flow: Flow) -> tuple[tuple[int, ...], ...]:
    """Each holder's plazas on entry, home first: its share of the region's plazas, rounded,
    at least its home; the nearest free ones to its home by edges inside the region, then by
    id. Producers choose first, among the plazas of their own country."""
    terms = region.flow
    assert terms is not None
    ids = {p.key: p.id for p in region.plazas}
    country = {p.key: p.country for p in region.plazas}
    near: dict[str, set[str]] = {k: set() for k in ids}
    for e in region.edges:
        near[e.a].add(e.b)
        near[e.b].add(e.a)
    homes: list[str] = []
    own: list[str | None] = []
    for i, h in enumerate(flow.holders):
        if h.kind == PRODUCER_HOLDER:
            p = next(p for p in terms.producers if p.producer_id == h.ordinal)
            homes.append(p.home)
            own.append(p.country)
        else:
            homes.append(terms.holders[i].home)
            own.append(None)
    taken = set(homes)
    out: dict[int, tuple[int, ...]] = {}
    order = sorted(range(len(homes)), key=lambda i: (own[i] is None, i))
    for i in order:
        h, home, where = flow.holders[i], homes[i], own[i]
        want = max(1, (h.share_bp * len(ids) + BP // 2) // BP)
        got, todo, seen = [home], [home], {home}
        while todo and len(got) < want:
            nxt = sorted({n for k in todo for n in near[k]} - seen, key=lambda k: ids[k])
            seen |= set(nxt)
            for k in nxt:
                if len(got) < want and k not in taken and where in (None, country[k]):
                    got.append(k)
                    taken.add(k)
            todo = nxt
        out[i] = tuple(ids[k] for k in got)
    return tuple(out[i] for i in range(len(homes)))


def enter_region(
    state: CoreState, rng: RngFactory, data: GameData, region_id: int
) -> tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]:
    """The flow becomes plazas and rivals (module docstring). `data` may be any view."""
    state = start_corridors(state, rng, data)
    corridors = state.sub(Corridors)
    region, flow = data.corridors.region(region_id), corridors.flow(region_id)
    assert region is not None and region.flow is not None and flow is not None
    terms = data.balance.corridors.entry
    entries: list[LedgerEntry] = []
    if data.balance.rivals.enabled:
        for i, (holder, plazas) in enumerate(zip(flow.holders, ground(region, flow), strict=True)):
            if holder.kind == PRODUCER_HOLDER:
                p = next(p for p in region.flow.producers if p.producer_id == holder.ordinal)
                size, key, kind = data.rivals.size(p.size), PRODUCER_KEY + p.producer_id, PRODUCER
            else:
                size = data.rivals.size(region.flow.holders[i].size)
                key, kind = REGIONAL_KEY + holder.ordinal, REGIONAL
            profile = regional_profile(rng, data, state.meta.start_turn, key, size, set())
            state, _rival, stake = regional_rival(
                state,
                data,
                profile,
                kind=kind,
                ordinal=holder.ordinal,
                name=holder.name,
                personality=p.personality if kind == PRODUCER else profile.personality,
                size=size,
                plazas=plazas,
                control_bp=min(
                    BP, terms.control_base_bp + terms.control_share_bp * holder.share_bp // BP
                ),
                loyalty_bp=min(
                    BP, terms.loyalty_base_bp + terms.loyalty_share_bp * holder.share_bp // BP
                ),
            )
            entries += stake
    corridors = replace(
        state.sub(Corridors),
        entered=(*corridors.entered, (region_id, state.turn)),
        flows=tuple(f for f in corridors.flows if f.region_id != region_id),
    )
    from plaza.sim.abroad import open_region_market

    state = _know_places(state.with_sub(corridors), region)
    state = open_region_market(state, data, region.key)  # PL-M14b
    item = inbox_item(state.turn, PLAYER_ORG_ID, "region_entered", region=region.name)
    return state, tuple(entries), (item,)


def enter_for_claim(
    state: CoreState, rng: RngFactory, data: GameData, plaza_id: int | None
) -> tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]:
    """Before a unit is sent to a plaza: if it lies in a region not entered and next to a
    plaza the player holds, the region is entered. The claim itself is judged after, on the
    live map; if it is refused, the whole action is, and nothing here is kept."""
    if plaza_id is None or is_live(state, region_of(data, plaza_id)):
        return state, (), ()
    held = set(state.sub(Territory).held_ids())
    if not held.intersection(data.regions.neighbours(plaza_id)):
        return state, (), ()
    return enter_region(state, rng, data, region_of(data, plaza_id))


def _know_places(state: CoreState, region: Region) -> CoreState:
    """Familiarity with the region's plazas for everyone already met: none of them has worked
    there, so each starts at the lowest, known exactly. No draw. People met later draw theirs."""
    members = state.sub(Members)
    keys = tuple(p.key for p in region.plazas)
    fresh = tuple((k, UNKNOWN_PLACE) for k in keys)

    def person(p: Person) -> Person:
        return replace(
            p,
            familiarity=Familiarity((*p.familiarity.items, *fresh)),
            familiarity_peak=Familiarity((*p.familiarity_peak.items, *fresh)),
        )

    def reveal(r: RevealState) -> RevealState:
        known = tuple((fam_key(k), RevealRecord(0.0, 0.0, state.turn)) for k in keys)
        return replace(r, attributes=(*r.attributes, *known))

    return state.with_sub(
        replace(
            members,
            people=tuple(person(p) for p in members.people),
            reveals=tuple(reveal(r) for r in members.reveals),
        )
    )
