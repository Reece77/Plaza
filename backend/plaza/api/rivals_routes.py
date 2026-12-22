"""The rivals API (PL-M7a sub-task 13): the Rivals table, an organisation's page, World news
and History.

Responses are built only from `plaza.sim.rivals_views` (SC-0008): bands, ranges, names and
dates. No response carries a rival's true strength, cash, heat, morale, intel, personality
weights or a figure's leadership or confidence.
"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel
from simcore.kernel.calendar import format_turn

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim.rivals_views import (
    HistoryView,
    MoveView,
    RivalRowView,
    history_view,
    news_view,
    rival_page,
    rivals_view,
)


class MoveOut(BaseModel):
    id: int
    turn: int
    date_label: str
    rival_id: int  # 0: the line is about the player's organisation, not a rival's move
    action: str
    target_kind: str
    target_id: int
    line: str


class StrengthOut(BaseModel):
    low: str  # weak, fair, strong or dominant
    high: str


class RivalOut(BaseModel):
    id: int
    name: str
    kind: str  # generated or splinter
    status: str  # active or collapsed
    personality: str
    leader: str
    size_band: str
    strength: StrengthOut
    plazas: list[int]
    claims: list[int]
    products: list[str]
    last_moves: list[MoveOut]


class RivalsOut(BaseModel):
    rivals: list[RivalOut]


class FigureOut(BaseModel):
    person_id: int
    name: str
    role: str
    leadership: str


class PlazaRefOut(BaseModel):
    plaza_id: int
    name: str
    claim: bool


class RouteRefOut(BaseModel):
    route_id: int
    name: str
    through: list[str]


class HistoryOut(BaseModel):
    org_id: int
    year: int
    name: str
    plazas: int
    members_band: str
    products: list[str]
    wars: int
    alliances: int


class ResearchBandOut(BaseModel):
    branch: str
    band: Literal["none", "some", "much"]


class RivalPageOut(BaseModel):
    rival: RivalOut
    summary: str
    founded_label: str
    figures: list[FigureOut]
    territory: list[PlazaRefOut]
    routes_through_player: list[RouteRefOut]
    relation: str
    history: list[HistoryOut]
    research: list[ResearchBandOut]  # PL-M11: a band per branch, never a node or progress


class NewsOut(BaseModel):
    news: list[MoveOut]


class HistoryListOut(BaseModel):
    history: list[HistoryOut]


def _move(m: MoveView, start: tuple[int, int]) -> MoveOut:
    return MoveOut(
        id=m.id,
        turn=m.turn,
        date_label=format_turn(m.turn, start),
        rival_id=m.rival_id,
        action=m.action,
        target_kind=m.target_kind,
        target_id=m.target_id,
        line=m.line,
    )


def _rival(v: RivalRowView, start: tuple[int, int]) -> RivalOut:
    return RivalOut(
        id=v.id,
        name=v.name,
        kind=v.kind,
        status=v.status,
        personality=v.personality,
        leader=v.leader,
        size_band=v.size_band,
        strength=StrengthOut(low=v.strength.low, high=v.strength.high),
        plazas=list(v.plazas),
        claims=list(v.claims),
        products=list(v.products),
        last_moves=[_move(m, start) for m in v.last_moves],
    )


def _history(h: HistoryView) -> HistoryOut:
    return HistoryOut(
        org_id=h.org_id,
        year=h.year,
        name=h.name,
        plazas=h.plazas,
        members_band=h.members_band,
        products=list(h.products),
        wars=h.wars,
        alliances=h.alliances,
    )


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _balances = saves.read_state(path)
        return state, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/rivals",
        response_model=RivalsOut,
        responses=errors,
        operation_id="getRivals",
    )
    def get_rivals(slug: str) -> RivalsOut:
        """Every rival organisation: size and strength as bands, plazas, products, last moves."""
        state, data = _read(slug)
        start = state.meta.start_ym
        return RivalsOut(rivals=[_rival(v, start) for v in rivals_view(state, data)])

    @router.get(
        "/api/saves/{slug}/rivals/{rival_id}",
        response_model=RivalPageOut,
        responses=errors,
        operation_id="getRival",
    )
    def get_rival(slug: str, rival_id: int) -> RivalPageOut:
        """An organisation's page: figures, territory, routes through the player's plazas,
        relation with the player and History by year."""
        state, data = _read(slug)
        start = state.meta.start_ym
        v = rival_page(state, data, rival_id)
        return RivalPageOut(
            rival=_rival(v.row, start),
            summary=v.summary,
            founded_label=format_turn(v.founded_turn, start),
            figures=[
                FigureOut(person_id=f.person_id, name=f.name, role=f.role, leadership=f.leadership)
                for f in v.figures
            ],
            territory=[
                PlazaRefOut(plaza_id=p.plaza_id, name=p.name, claim=p.claim) for p in v.territory
            ],
            routes_through_player=[
                RouteRefOut(route_id=r.route_id, name=r.name, through=list(r.through))
                for r in v.routes_through_player
            ],
            relation=v.relation,
            history=[_history(h) for h in v.history],
            research=[ResearchBandOut(branch=b.branch, band=b.band) for b in v.research],
        )

    @router.get(
        "/api/saves/{slug}/news",
        response_model=NewsOut,
        responses=errors,
        operation_id="getWorldNews",
    )
    def get_news(slug: str, org_id: int | None = None, action: str | None = None) -> NewsOut:
        """World news, newest first, optionally for one organisation or one kind of move."""
        state, _data = _read(slug)
        start = state.meta.start_ym
        return NewsOut(news=[_move(m, start) for m in news_view(state, org_id, action)])

    @router.get(
        "/api/saves/{slug}/history",
        response_model=HistoryListOut,
        responses=errors,
        operation_id="getHistory",
    )
    def get_history(slug: str) -> HistoryListOut:
        """Every organisation's December rows, the player's included."""
        state, _data = _read(slug)
        return HistoryListOut(history=[_history(h) for h in history_view(state)])

    return router
