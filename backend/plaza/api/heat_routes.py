"""The heat API (PL-M5a sub-task 12): the organisation's band, trend and terms' shares; the
press; tables of people, sites and routes with band and trend; each plaza's band; Explain on
the organisation, a person, site or route, a plaza and the press; and the inbox lines the
heat phase writes.

Responses are built only from `plaza.sim.heat_views` (SC-0008): bands, trends and shares in
5% steps. No response carries an exact heat value.
"""

from __future__ import annotations

from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim.heat_views import (
    HeatRecordView,
    HeatShare,
    OrganisationHeatView,
    PlazaHeatView,
    explain_record,
    heat_screen,
    organisation_view,
    plaza_view,
    press_view,
)

TEMPLATES: Final[dict[str, str]] = {
    "heat_band_up": "Heat on {subject} has risen to {band}.",
    "heat_band_down": "Heat on {subject} has fallen to {band}.",
    "heat_org_band": "The organisation's heat is now {band}.",
    "seizure_cost_control": "A seizure on {route} cost control in {plaza}.",
}

type Band = Literal["low", "raised", "high", "severe", "extreme"]
type Trend = Literal["rising", "steady", "falling"]
type Level = Literal["person", "site", "route"]


class HeatShareOut(BaseModel):
    key: str
    label: str
    pct: int  # in 5% steps


class HeatRecordOut(BaseModel):
    level: str
    id: int
    name: str
    band: Band
    month: Trend
    year: Trend
    shares: list[HeatShareOut]


class HottestOut(BaseModel):
    level: str
    id: int
    name: str
    band: Band


class OrganisationHeatOut(BaseModel):
    band: Band
    month: Trend
    year: Trend
    shares: list[HeatShareOut]
    hottest: list[HottestOut]


class PlazaHeatOut(BaseModel):
    plaza_id: int
    name: str
    band: Band
    shares: list[HeatShareOut]


class HeatOut(BaseModel):
    organisation: OrganisationHeatOut
    press: HeatRecordOut
    people: list[HeatRecordOut]
    sites: list[HeatRecordOut]
    routes: list[HeatRecordOut]
    plazas: list[PlazaHeatOut]


def _shares(items: tuple[HeatShare, ...]) -> list[HeatShareOut]:
    return [HeatShareOut(key=s.key, label=s.label, pct=s.pct) for s in items]


def record_out(v: HeatRecordView) -> HeatRecordOut:
    return HeatRecordOut(
        level=v.level,
        id=v.target_id,
        name=v.name,
        band=v.band,
        month=v.month,
        year=v.year,
        shares=_shares(v.shares),
    )


def organisation_out(v: OrganisationHeatView) -> OrganisationHeatOut:
    return OrganisationHeatOut(
        band=v.band,
        month=v.month,
        year=v.year,
        shares=_shares(v.shares),
        hottest=[
            HottestOut(level=h.level, id=h.target_id, name=h.name, band=h.band) for h in v.hottest
        ],
    )


def plaza_out(v: PlazaHeatView) -> PlazaHeatOut:
    return PlazaHeatOut(
        plaza_id=v.plaza_id,
        name=v.name,
        band=v.band,
        shares=_shares(v.shares),
    )


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, balances = saves.read_state(path)
        return state, balances, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/heat",
        response_model=HeatOut,
        responses=errors,
        operation_id="getHeat",
    )
    def get_heat(slug: str) -> HeatOut:
        """Heat by band: the organisation, the press, people, sites, routes and plazas."""
        state, balances, data = _read(slug)
        v = heat_screen(state, data, balances)
        return HeatOut(
            organisation=organisation_out(v.organisation),
            press=record_out(v.press),
            people=[record_out(r) for r in v.people],
            sites=[record_out(r) for r in v.sites],
            routes=[record_out(r) for r in v.routes],
            plazas=[plaza_out(p) for p in v.plazas],
        )

    @router.get(
        "/api/saves/{slug}/heat/explain/organisation",
        response_model=OrganisationHeatOut,
        responses=errors,
        operation_id="getHeatExplainOrganisation",
    )
    def get_explain_organisation(slug: str) -> OrganisationHeatOut:
        """The organisation's band, trend, each term's share and its hottest records."""
        state, balances, data = _read(slug)
        return organisation_out(organisation_view(state, data, balances))

    @router.get(
        "/api/saves/{slug}/heat/explain/press",
        response_model=HeatRecordOut,
        responses=errors,
        operation_id="getHeatExplainPress",
    )
    def get_explain_press(slug: str) -> HeatRecordOut:
        """The press index's band, trend and sources' shares."""
        state, _balances, data = _read(slug)
        return record_out(press_view(state, data))

    @router.get(
        "/api/saves/{slug}/heat/explain/plaza/{plaza_id}",
        response_model=PlazaHeatOut,
        responses=errors,
        operation_id="getHeatExplainPlaza",
    )
    def get_explain_plaza(slug: str, plaza_id: int) -> PlazaHeatOut:
        """A held or claimed plaza's band, with the share of its sites, people and routes."""
        state, _balances, data = _read(slug)
        return plaza_out(plaza_view(state, data, plaza_id))

    @router.get(
        "/api/saves/{slug}/heat/explain/{level}/{target_id}",
        response_model=HeatRecordOut,
        responses=errors,
        operation_id="getHeatExplainRecord",
    )
    def get_explain_record(slug: str, level: Level, target_id: int) -> HeatRecordOut:
        """A person's, site's or route's band, trend and each source's share."""
        state, _balances, data = _read(slug)
        return record_out(explain_record(state, data, level, target_id))

    return router
