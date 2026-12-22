"""What the player sees of the world's regions (PL-M14; ADR PL-0015; SC-0008).

An entered region is shown by its plazas' holders, which the map shows anyway. A region not
entered is shown by estimates only: each holder's share as a range of ten points, and its
traffic and the agency's presence as words. The flow's true figures never leave the engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.kernel.calendar import turn_to_ym
from simcore.state import CoreState

from plaza.sim.conflict_state import Conflict
from plaza.sim.corridors import ENTERED, flow_terms, region_of, region_status
from plaza.sim.corridors_data import BP, Region
from plaza.sim.corridors_state import Corridors
from plaza.sim.data_models import GameData
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID, Organisation
from plaza.sim.territory_state import Territory

ESTIMATE_STEP: Final = 1000  # tunable-exempt: a share is shown as a range of ten points
TRAFFIC: Final = ("quiet", "usual", "busy")
PRESENCE: Final = ("light", "usual", "heavy")


@dataclass(frozen=True, slots=True)
class RegionHolder:
    """An organisation's share of a region: exact (`low` = `high`) once it is entered."""

    org_id: int | None  # None while the region is a flow: no organisation is simulated
    name: str
    share_low_bp: int
    share_high_bp: int


@dataclass(frozen=True, slots=True)
class RegionView:
    id: int
    key: str
    name: str
    kind: str
    status: Literal["entered", "trading", "unentered"]
    entered_turn: int | None
    plazas: int
    held: int  # the player's
    claims: int
    holders: tuple[RegionHolder, ...]  # the largest share first
    estimated: bool
    traffic: str | None  # a flow's; None once entered
    presence: str
    wars: int  # active wars over a plaza here


@dataclass(frozen=True, slots=True)
class JoinView:
    a: int
    b: int
    a_region: int
    b_region: int
    by: str


@dataclass(frozen=True, slots=True)
class OfferedAlliance:
    rival_id: int
    rival: str
    until_turn: int


@dataclass(frozen=True, slots=True)
class WorldView:
    regions: tuple[RegionView, ...]
    joins: tuple[JoinView, ...]
    offers: tuple[OfferedAlliance, ...]


def _word(value: int, lines: tuple[int, int], words: tuple[str, str, str]) -> str:
    return words[(value >= lines[0]) + (value > lines[1])]


def _holders(state: CoreState, data: GameData, region: Region, ids: set[int]) -> list[RegionHolder]:
    flow = state.sub(Corridors).flow(region.id)
    if flow is not None:
        out = []
        for h in flow.holders:
            low = h.share_bp // ESTIMATE_STEP * ESTIMATE_STEP
            out.append(RegionHolder(None, h.name, low, min(BP, low + ESTIMATE_STEP)))
        return out
    counts = [
        (r.id, r.name, len(ids.intersection(r.held_ids()))) for r in state.sub(Rivals).active()
    ]
    mine = len(ids.intersection(state.sub(Territory).held_ids()))
    counts.append((PLAYER_ORG_ID, state.sub(Organisation).name, mine))
    total = max(1, len(ids))
    return [RegionHolder(i, n, c * BP // total, c * BP // total) for i, n, c in counts if c]


def region_view(state: CoreState, data: GameData, region: Region) -> RegionView:
    corridors, terr = state.sub(Corridors), state.sub(Territory)
    bal = data.balance.corridors.flow
    ids = {p.id for p in data.world.plazas if region_of(data, p.id) == region.id}
    holders = _holders(state, data, region, ids)
    holders.sort(key=lambda h: (-h.share_low_bp, h.name))
    flow, terms = corridors.flow(region.id), flow_terms(data, region.id)
    year = turn_to_ym(state.turn, state.meta.start_ym)[0]
    presence = BP if terms is None else terms.presence.in_year(year)
    status = region_status(state, data, region.id)
    return RegionView(
        id=region.id,
        key=region.key,
        name=region.name,
        kind=region.kind,
        status="entered"
        if status == ENTERED
        else "trading"
        if status == "trading"
        else "unentered",
        entered_turn=dict(corridors.entered).get(region.id),
        plazas=len(ids),
        held=len(ids.intersection(terr.held_ids())),
        claims=sum(1 for h in terr.holds if h.claim and h.plaza_id in ids),
        holders=tuple(holders),
        estimated=flow is not None,
        traffic=None if flow is None else _word(flow.traffic_bp, bal.traffic_lines_bp, TRAFFIC),
        presence=_word(presence, bal.presence_lines_bp, PRESENCE),
        wars=sum(1 for w in state.sub(Conflict).active_wars() if ids.intersection(w.plazas)),
    )


def world_view(state: CoreState, data: GameData) -> WorldView:
    ids = {p.key: p.id for p in data.world.plazas}
    rivals = state.sub(Rivals)
    return WorldView(
        regions=tuple(region_view(state, data, r) for r in data.corridors.regions),
        joins=tuple(
            JoinView(
                a=ids[j.a],
                b=ids[j.b],
                a_region=region_of(data, ids[j.a]),
                b_region=region_of(data, ids[j.b]),
                by=j.by,
            )
            for j in data.corridors.joins
        ),
        offers=tuple(
            OfferedAlliance(o.rival_id, r.name, o.until_turn)
            for o in state.sub(Corridors).offers
            if (r := rivals.rival(o.rival_id)) is not None
        ),
    )
