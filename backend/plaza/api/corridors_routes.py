"""The world view (PL-M14; ADR PL-0015): every region with what the player knows of it, the
joins between them, and the alliances rivals have offered. A region not entered carries
estimates only (`plaza.sim.corridors_views`)."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel
from simcore.kernel.calendar import format_turn

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim.corridors_views import RegionView, world_view


class RegionHolderOut(BaseModel):
    org_id: int | None  # none while the region is not entered
    name: str
    share_low_bp: int
    share_high_bp: int


class WorldRegionOut(BaseModel):
    id: int
    key: str
    name: str
    kind: Literal["corridor", "market"]
    status: Literal["entered", "trading", "unentered"]
    entered_label: str | None
    plazas: int
    held: int
    claims: int
    holders: list[RegionHolderOut]
    estimated: bool  # the holders' shares and the traffic are estimates
    traffic: str | None
    presence: str
    wars: int


class RegionJoinOut(BaseModel):
    a: int
    b: int
    a_region: int
    b_region: int
    by: Literal["sea", "land"]


class AllianceOfferOut(BaseModel):
    rival_id: int
    rival: str
    until_label: str  # the last month it stays open


class WorldOut(BaseModel):
    regions: list[WorldRegionOut]
    joins: list[RegionJoinOut]
    offers: list[AllianceOfferOut]


def _region(v: RegionView, start: tuple[int, int]) -> WorldRegionOut:
    return WorldRegionOut(
        id=v.id,
        key=v.key,
        name=v.name,
        kind="market" if v.kind == "market" else "corridor",
        status=v.status,
        entered_label=None if v.entered_turn is None else format_turn(v.entered_turn, start),
        plazas=v.plazas,
        held=v.held,
        claims=v.claims,
        holders=[
            RegionHolderOut(
                org_id=h.org_id,
                name=h.name,
                share_low_bp=h.share_low_bp,
                share_high_bp=h.share_high_bp,
            )
            for h in v.holders
        ],
        estimated=v.estimated,
        traffic=v.traffic,
        presence=v.presence,
        wars=v.wars,
    )


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    @router.get(
        "/api/saves/{slug}/world",
        response_model=WorldOut,
        responses=errors,
        operation_id="getWorld",
    )
    def get_world(slug: str) -> WorldOut:
        """Every region: entered, traded through or not, with its holders and wars."""
        state, _ = saves.read_state(saves.open_save(get_settings().resolved_save_dir(), slug))
        start = state.meta.start_ym
        v = world_view(state, loader.data_for(state))
        return WorldOut(
            regions=[_region(r, start) for r in v.regions],
            joins=[
                RegionJoinOut(
                    a=j.a,
                    b=j.b,
                    a_region=j.a_region,
                    b_region=j.b_region,
                    by="sea" if j.by == "sea" else "land",
                )
                for j in v.joins
            ],
            offers=[
                AllianceOfferOut(
                    rival_id=o.rival_id,
                    rival=o.rival,
                    until_label=format_turn(o.until_turn, start),
                )
                for o in v.offers
            ],
        )

    return router
