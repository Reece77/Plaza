"""Generating rival organisations (PL-M7a sub-tasks 2 and 10; brief questions 2 and 3).

New game generates the five rivals of `rivals.generation.sizes` on `org_gen`, key
`(org_index,)`, at the save's first turn, after every other New-game draw, so no earlier draw
moves. A save made before PL-M7a gains them at its next month with the same keyed draws (the
rivals phase calls `ensure_rivals`). Each rival draws, in this order: its personality, its name
form and place word, its home, its figures' names and leadership, and one number per catalogue
route. A splinter (a crew that split away, PL-M6) becomes a rival of kind `splinter` with the
next ordinal (`splinter_rival`).

Every organisation and person is generated (ADR PL-0008 section 3): names fill the fictional
forms of rivals.yaml with a fictional place word or a surname drawn from names.yaml.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import Final

import numpy as np
from simcore.governance import Body, Member
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.rng import RngFactory
from simcore.people.generator import draw_name
from simcore.state import CoreState

from plaza.sim.books import CLEAN, CLEAN_CASH, DIRTY, DIRTY_CASH, DIRTY_EQUITY
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.rivals_data import SizeTemplate
from plaza.sim.rivals_state import (
    ACTIVE,
    GENERATED,
    LEADER,
    LIEUTENANT,
    PRODUCER,
    REGIONAL,
    SPLINTER,
    Figure,
    Holding,
    Pool,
    Rival,
    RivalMove,
    Rivals,
    figure_id,
)
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory_state import Territory

STREAM: Final = "org_gen"  # row 34, drawn only through `org_gen`
CLEAN_EQUITY = "C3000_leader_equity"
BODY_KEY = "rival_council"
COUNCIL_THRESHOLD_BP = 5_001  # tunable-exempt: a rival council's simple majority
LEADERSHIP_MEAN = 11.0  # tunable-exempt: a figure's mean leadership (1-20), as a lieutenant
LEADERSHIP_SD = 3.0  # tunable-exempt


def distances(data: GameData, start_key: str) -> dict[str, int]:
    """Edges from `start_key` to every plaza (the map is connected, PL-M0b)."""
    neighbours = data.plazas.neighbours()
    out = {start_key: 0}
    todo = [start_key]
    while todo:
        nxt: list[str] = []
        for key in todo:
            for n in neighbours[key]:
                if n not in out:
                    out[n] = out[key] + 1
                    nxt.append(n)
        todo = sorted(nxt)
    return out


def taken_plazas(state: CoreState) -> set[int]:
    """Plazas any organisation holds or claims, and splinters' plazas."""
    taken = {h.plaza_id for h in state.sub(Territory).holds}
    taken |= {s.plaza_id for s in state.sub(Council).splinters}
    for r in state.sub(Rivals).rivals:
        if r.active:
            taken |= {h.plaza_id for h in r.holdings}
    return taken


def ensure_rivals(
    state: CoreState, rng: RngFactory, data: GameData
) -> tuple[CoreState, tuple[LedgerEntry, ...]]:
    """Generate the rivals once (New game, or a save made before PL-M7a); a no-op after, and
    while `rivals.enabled` is false."""
    rivals = state.sub(Rivals)
    if rivals.generated or not data.balance.rivals.enabled:
        return state, ()
    gen_terms = data.balance.rivals.generation
    entries: list[LedgerEntry] = []
    rivals = replace(rivals, next_id=max(rivals.next_id, gen_terms.first_id))
    state = state.with_sub(rivals)
    for index, size_key in enumerate(gen_terms.sizes):
        state, made = _generate_one(state, rng, data, index, data.rivals.size(size_key))
        entries += made
    state = splinters_to_rivals(state, rng, data)
    return state.with_sub(replace(state.sub(Rivals), generated=True)), tuple(entries)


def org_gen(rng: RngFactory, turn: int, key: int) -> np.random.Generator:
    """The one call site of `org_gen` (row 34): a generated rival's key is its index (0-4),
    a splinter rival's 1000 + its ordinal, so the two never share a stream."""
    return rng.stream(turn, "org_gen", key)


def _generate_one(
    state: CoreState, rng: RngFactory, data: GameData, index: int, size: SizeTemplate
) -> tuple[CoreState, tuple[LedgerEntry, ...]]:
    defs, terms = data.rivals, data.balance.rivals.generation
    rivals = state.sub(Rivals)
    turn = state.meta.start_turn
    gen = org_gen(rng, turn, index)
    # 1. personality (the splinters' own is not drawn for a generated rival)
    choices = [p.key for p in defs.personalities if p.key != defs.splinter_personality]
    personality = choices[int(gen.integers(0, len(choices)))]
    # 2. name form and place word
    form = defs.names.forms[int(gen.integers(0, len(defs.names.forms)))]
    place_at = int(gen.integers(0, len(defs.names.places)))
    # 3. home: a free plaza at least `home_min_distance` edges from the start plaza
    u_home = float(gen.random())
    # 4. figures: the leader, then the lieutenants
    figure_names = [
        draw_name(gen, data.people, defs.names.surname_pool) for _ in range(size.lieutenants + 1)
    ]
    leadership = [float(gen.normal(LEADERSHIP_MEAN, LEADERSHIP_SD)) for _ in figure_names]
    # 5. one number per catalogue route
    route_u = [float(gen.random()) for _ in data.routes.routes]

    rid = rivals.next_id
    used_names = {r.name for r in rivals.rivals}
    name = _name(form, place_at, figure_names[0][1], defs.names.places, used_names)
    start = data.plazas.plaza(data.balance.territory.start_plaza)
    assert start is not None  # check_consistency
    dist = distances(data, start.key)
    taken = taken_plazas(state)
    allowed = {p.id for p in data.plazas.plazas if p.country == start.country}
    homes = [
        p.id
        for p in data.plazas.plazas
        if p.country == start.country
        and dist[p.key] >= terms.home_min_distance
        and p.id not in taken
    ]
    figures = tuple(
        Figure(
            person_id=figure_id(rid, n),
            name=f"{first} {last}",
            role=LEADER if n == 0 else LIEUTENANT,
            leadership=min(max(lead, 1.0), 20.0),
        )
        for n, ((first, last), lead) in enumerate(zip(figure_names, leadership, strict=True))
    )
    plazas: list[int] = []
    if homes:
        home = homes[min(int(u_home * len(homes)), len(homes) - 1)]
        plazas = _cluster(data, allowed, home, size.plazas, taken, dist, terms.home_min_distance)
    holdings = tuple(
        Holding(
            plaza_id=pid,
            figure_id=figures[n % len(figures)].person_id,
            since_turn=turn,
            control_bp=terms.start_control_bp,
            loyalty_bp=terms.start_loyalty_bp,
        )
        for n, pid in enumerate(plazas)
    )
    rival = Rival(
        id=rid,
        kind=GENERATED,
        ordinal=index,
        name=name,
        personality=personality,
        size=size.key,
        status=ACTIVE,
        founded_turn=turn,
        home_plaza_id=plazas[0] if plazas else 0,
        figures=figures,
        body=_body(rid, figures, terms.start_confidence),
        pools=tuple(
            Pool(role, n, size.security.get(role, terms.default_security))
            for role, n in sorted(size.pools.items())
            if n > 0
        ),
        capacity=_capacity(data, size, index),
        routes=_routes(data, holdings, size.routes, route_u),
        holdings=tuple(sorted(holdings, key=lambda h: h.plaza_id)),
        morale=terms.start_morale,
    )
    rivals = replace(rivals.put(rival), next_id=rid + 1)
    return state.with_sub(rivals), _stake(rid, state.turn, size.dirty_cents, size.clean_cents)


def _capacity(data: GameData, size: SizeTemplate, index: int) -> tuple[tuple[str, int], ...]:
    """The size's capacity with the rival slot's product mix merged on (PL-M7c; no draw)."""
    caps = dict(size.capacity)
    mixes = data.balance.rivals.generation.mixes
    mix = data.rivals.mix(mixes[index]) if index < len(mixes) else None
    if mix is not None:
        caps.update(mix.capacity)
    return tuple(sorted((p, n) for p, n in caps.items() if n > 0))


def _name(form: str, place_at: int, surname: str, places: tuple[str, ...], used: set[str]) -> str:
    """The form filled with the drawn place word (or the leader's surname); a name already
    taken moves to the next place word."""
    for step in range(len(places) + 1):
        word = places[(place_at + step) % len(places)]
        name = form.replace("{place}", word).replace("{surname}", surname)
        if "{surname}" in form and step:
            name = f"{name} of {word}"
        if name not in used:
            return name
    return f"{form.replace('{place}', places[place_at]).replace('{surname}', surname)} {len(used)}"


def _cluster(
    data: GameData,
    allowed: set[int],
    home: int,
    count: int,
    taken: set[int],
    dist: dict[str, int],
    min_distance: int,
) -> list[int]:
    """The home and the nearest free plazas around it (by edges, then id), in the start
    plaza's country and never on or beside the start plaza."""
    neighbours = data.plazas.neighbours()
    keys = {p.id: p.key for p in data.plazas.plazas}
    ids = {p.key: p.id for p in data.plazas.plazas}
    home_key = keys[home]
    local = {home_key: 0}
    todo = [home_key]
    while todo:
        nxt: list[str] = []
        for key in todo:
            for n in neighbours[key]:
                if n not in local:
                    local[n] = local[key] + 1
                    nxt.append(n)
        todo = sorted(nxt)
    order = sorted(
        (d, ids[k])
        for k, d in local.items()
        if ids[k] in allowed and ids[k] not in taken and dist[k] >= min_distance
    )
    return [pid for _, pid in order[:count]]


def _routes(
    data: GameData, holdings: Iterable[Holding], count: int, draws: list[float]
) -> tuple[int, ...]:
    """The catalogue routes carrying product that pass most of its plazas or their
    neighbours, ties broken by its draw for each route."""
    neighbours = data.plazas.neighbours()
    keys = {p.id: p.key for p in data.plazas.plazas}
    near: set[str] = set()
    for h in holdings:
        near.add(keys[h.plaza_id])
        near.update(neighbours[keys[h.plaza_id]])
    scored = []
    for route, u in zip(data.routes.routes, draws, strict=True):
        method = data.routes.method(route.method)
        if method is None or "product" not in method.carries:
            continue
        scored.append((-sum(k in near for k in route.path), u, route.id))
    return tuple(sorted(rid for _, _, rid in sorted(scored)[:count]))


def _body(rid: int, figures: tuple[Figure, ...], confidence: float) -> Body:
    return Body(
        id=rid,
        key=BODY_KEY,
        members=tuple(
            Member(f.person_id, 1, confidence) for f in sorted(figures, key=lambda f: f.person_id)
        ),
        leader_id=figures[0].person_id,
    )


def _stake(rid: int, turn: int, dirty: int, clean: int) -> tuple[LedgerEntry, ...]:
    out = []
    if dirty > 0:
        out.append(
            LedgerEntry.transfer(
                turn=turn,
                entity_id=rid,
                memo="Starting cash",
                debit=DIRTY_CASH,
                credit=DIRTY_EQUITY,
                amount=dirty,
                book=DIRTY,
            )
        )
    if clean > 0:
        out.append(
            LedgerEntry.transfer(
                turn=turn,
                entity_id=rid,
                memo="Starting clean holdings",
                debit=CLEAN_CASH,
                credit=CLEAN_EQUITY,
                amount=clean,
                book=CLEAN,
            )
        )
    return tuple(out)


# --- the regions' organisations (PL-M14; ADR PL-0015) ------------------------------------------

REGIONAL_KEY: Final = 2000  # tunable-exempt: `org_gen` keys from 2000, clear of 0-4 and 1000+
PRODUCER_KEY: Final = 3000  # tunable-exempt: and a producer's figures from 3000


@dataclass(frozen=True, slots=True)
class Profile:
    """What `org_gen` draws for a region's organisation: the same at New game (its name in
    the flow) and at entry (the organisation itself), because its key and turn are."""

    personality: str
    name: str
    figures: tuple[tuple[str, float], ...]  # (name, leadership), the leader first


def regional_profile(
    rng: RngFactory, data: GameData, turn: int, key: int, size: SizeTemplate, used: set[str]
) -> Profile:
    """Draws, in order: personality, name form, place word, the figures' names, their
    leadership."""
    defs = data.rivals
    gen = org_gen(rng, turn, key)
    choices = [p.key for p in defs.personalities if p.key != defs.splinter_personality]
    personality = choices[int(gen.integers(0, len(choices)))]
    form = defs.names.forms[int(gen.integers(0, len(defs.names.forms)))]
    place_at = int(gen.integers(0, len(defs.names.places)))
    names = [
        draw_name(gen, data.people, defs.names.surname_pool) for _ in range(size.lieutenants + 1)
    ]
    leadership = [float(gen.normal(LEADERSHIP_MEAN, LEADERSHIP_SD)) for _ in names]
    return Profile(
        personality=personality,
        name=_name(form, place_at, names[0][1], defs.names.places, used),
        figures=tuple(
            (f"{first} {last}", min(max(lead, 1.0), 20.0))
            for (first, last), lead in zip(names, leadership, strict=True)
        ),
    )


def regional_rival(
    state: CoreState,
    data: GameData,
    profile: Profile,
    *,
    kind: str,
    ordinal: int,
    name: str,
    personality: str,
    size: SizeTemplate,
    plazas: tuple[int, ...],
    control_bp: int,
    loyalty_bp: int,
) -> tuple[CoreState, Rival, tuple[LedgerEntry, ...]]:
    """A holder of a region just entered becomes a rival: its plazas (home first), its size's
    members and stake, and no product capacity or routes, so it sells in no market (its income
    is its plazas' tax and the region's traffic). No draw."""
    terms = data.balance.rivals.generation
    rivals = state.sub(Rivals)
    rid = max(rivals.next_id, terms.first_id)
    figures = tuple(
        Figure(figure_id(rid, n), who, LEADER if n == 0 else LIEUTENANT, lead)
        for n, (who, lead) in enumerate(profile.figures)
    )
    rival = Rival(
        id=rid,
        kind=kind,
        ordinal=ordinal,
        name=name,
        personality=personality,
        size=size.key,
        status=ACTIVE,
        founded_turn=state.turn,
        home_plaza_id=plazas[0] if plazas else 0,
        figures=figures,
        body=_body(rid, figures, terms.start_confidence),
        pools=tuple(
            Pool(role, n, size.security.get(role, terms.default_security))
            for role, n in sorted(size.pools.items())
            if n > 0
        ),
        capacity=(),
        routes=(),
        holdings=tuple(
            Holding(
                plaza_id=pid,
                figure_id=figures[n % len(figures)].person_id,
                since_turn=state.turn,
                control_bp=control_bp,
                loyalty_bp=loyalty_bp,
            )
            for n, pid in sorted(enumerate(plazas), key=lambda x: x[1])
        ),
        morale=terms.start_morale,
    )
    rivals = replace(rivals.put(rival), next_id=rid + 1)
    stake = _stake(rid, state.turn, size.dirty_cents, size.clean_cents)
    return state.with_sub(rivals), rival, stake


# --- splinters (sub-task 10) -----------------------------------------------------------------


def splinter_rival(
    state: CoreState,
    rng: RngFactory,
    data: GameData,
    *,
    leader_name: str,
    plaza_id: int | None,
    members: dict[str, int],
    parent_id: int,
    turn: int,
) -> tuple[CoreState, Rival]:
    """A crew that split away becomes a rival of kind `splinter`: the challenger leads it,
    its pools are the members who left, it holds the plaza (if any) and its personality is
    the splinters' own. It draws one or two lieutenants and their leadership on `org_gen`,
    key `(1000 + ordinal,)`, apart from the generated rivals' keys."""
    defs, terms = data.rivals, data.balance.rivals.generation
    rivals = state.sub(Rivals)
    rid = max(rivals.next_id, terms.first_id)
    ordinal = rivals.next_splinter
    parent = rivals.rival(parent_id)
    regional = parent is not None and parent.kind in (REGIONAL, PRODUCER)  # PL-M14: sells nothing
    gen = org_gen(rng, turn, 1000 + ordinal)  # tunable-exempt: splinters' key range
    names = [draw_name(gen, data.people, defs.names.surname_pool) for _ in range(2)]
    leadership = [float(gen.normal(LEADERSHIP_MEAN, LEADERSHIP_SD)) for _ in range(3)]
    form = next((f for f in defs.names.forms if "{surname}" in f), defs.names.forms[0])
    surname = leader_name.split()[-1] if leader_name else names[0][1]
    name = _name(
        form,
        ordinal % len(defs.names.places),
        surname,
        defs.names.places,
        {r.name for r in rivals.rivals},
    )
    figures = (
        Figure(
            figure_id(rid, 0),
            leader_name or f"{names[0][0]} {names[0][1]}",
            LEADER,
            min(max(leadership[0], 1.0), 20.0),
        ),
        *(
            Figure(
                figure_id(rid, n + 1),
                f"{first} {last}",
                LIEUTENANT,
                min(max(leadership[n + 1], 1.0), 20.0),
            )
            for n, (first, last) in enumerate(names)
        ),
    )
    holdings: tuple[Holding, ...] = ()
    if plaza_id:
        holdings = (
            Holding(
                plaza_id,
                figures[0].person_id,
                turn,
                False,
                terms.start_control_bp,
                terms.start_loyalty_bp,
            ),
        )
    rival = Rival(
        id=rid,
        kind=SPLINTER,
        ordinal=ordinal,
        name=name,
        personality=defs.splinter_personality,
        size="small",
        status=ACTIVE,
        founded_turn=turn,
        home_plaza_id=plaza_id or 0,
        figures=figures,
        body=_body(rid, figures, terms.start_confidence),
        pools=tuple(
            Pool(role, n, terms.default_security) for role, n in sorted(members.items()) if n > 0
        ),
        capacity=() if regional else _splinter_capacity(data, sum(members.values())),
        routes=(),
        holdings=holdings,
        relations=((parent_id, -50),) if parent_id else (),  # tunable-exempt: the grievance
        morale=terms.start_morale,
    )
    move = RivalMove(
        id=rivals.next_move_id,
        turn=turn,
        rival_id=rid,
        action="split",
        target_kind="organisation",
        target_id=parent_id,
        line=f"{name} split away under {figures[0].name}.",
    )
    rivals = replace(
        rivals.put(rival),
        next_id=rid + 1,
        next_splinter=ordinal + 1,
        next_move_id=rivals.next_move_id + 1,
        news=(*rivals.news, move),
    )
    return state.with_sub(rivals), rival


def _splinter_capacity(data: GameData, members: int) -> tuple[tuple[str, int], ...]:
    """The smallest size's capacity, scaled by the members who left against its pools."""
    small = min(data.rivals.sizes, key=lambda s: sum(s.pools.values()))
    full = max(sum(small.pools.values()), 1)
    return tuple(
        sorted((p, n * members // full) for p, n in small.capacity.items() if n * members >= full)
    )


def splinters_to_rivals(state: CoreState, rng: RngFactory, data: GameData) -> CoreState:
    """PL-M6's splinter records not yet rivals (a save made before PL-M7a, or a crew that
    split away since the last rivals phase) become splinter rivals. The records stay in the
    council's history (press reads their month)."""
    rivals = state.sub(Rivals)
    people = state.sub(Members)
    for s in sorted(state.sub(Council).splinters, key=lambda s: s.id):
        if s.id <= rivals.last_splinter_id:
            continue
        person = people.person(s.leader_id)
        state, _ = splinter_rival(
            state,
            rng,
            data,
            leader_name="" if person is None else f"{person.first_name} {person.last_name}",
            plaza_id=s.plaza_id,
            members={"enforcer": s.members},
            parent_id=PLAYER_ORG_ID,
            turn=state.turn,
        )
        rivals = replace(state.sub(Rivals), last_splinter_id=s.id)
        state = state.with_sub(rivals)
    return state
