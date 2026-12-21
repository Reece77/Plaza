"""Heat's views and Explain (PL-M5a; spec 17; ADR PL-0005; SC-0008).

Heat is hidden: nothing here carries an exact value. A record shows its band, its trend over
the month and the year, and each source's share of its present heat in 5% steps, largest
first, with sources under 5% gathered as "other" (Reece, question 2). The organisation shows
its band, each roll-up term's share and its hottest person, site and route by band; a plaza
its band and the share of its sites, people and routes; the press its band and shares. The
views are pure functions of the state, from the numbers the heat phase uses.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.kernel.hidden import view
from simcore.kernel.ledger import LedgerBalances
from simcore.org.rules import OrgView
from simcore.state import CoreState

from plaza.sim.books_month import dirty_cash_of
from plaza.sim.data_models import GameData
from plaza.sim.errors import HeatNotFoundError, PlazaNotFoundError
from plaza.sim.heat import (
    band_name,
    organisation_terms,
    plaza_heat_terms,
    subject_name,
)
from plaza.sim.heat_data import HeatBalance
from plaza.sim.heat_state import PRESS_ID, Heat, HeatRecord
from plaza.sim.structure import org_view
from plaza.sim.territory import plaza_by_id

type Trend = Literal["rising", "steady", "falling"]

STEP: Final = 5  # tunable-exempt: shares shown in 5% steps (Reece, question 2)
OTHER: Final = "other"

SOURCE_LABELS: Final[dict[str, str]] = {
    # sites
    "standing": "Standing (the site or route itself)",
    "volume": "Volume moved or made",
    "supply": "Tracked inputs",
    # routes
    "flow_losses": "Losses in the flow",
    "seizures": "Named seizures",
    "delays": "Named shipments delayed",
    # people
    "site_work": "Work at a site",
    "route_work": "Work on a route",
    "plaza": "Holding or claiming a plaza",
    "contested": "A contested plaza",
    "heavy_tax": "Heavy tax",
    "low_loyalty": "Low local loyalty",
    "holder": "Plaza holder",
    "pay": "Pay above the market rate",
    "spending": "Conspicuous spending",
    "purchases": "Dirty cash in a front purchase",
    "sitdowns": "Lobbying sit-downs",
    "conflict": "A war",  # PL-M7b: people and the press
    "harm": "Market harm index",  # PL-M7d: sites and the press
    # press
    "audits": "Front audits",
    "splits": "Crews splitting away",
    "cases": "Enforcement outcomes",  # PL-M5b
    # PL-M5b: every level
    "enforcement": "Enforcement action",
    # relief (PL-M11, PL-M16)
    "concealment": "Concealment",
    "corruption": "Corruption",
    "events": "Answers to events",  # PL-M8
    "influence": "Reach exposed",  # PL-M16: the press
    # organisation terms
    "leader": "The leader",
    "people": "The hottest members",
    "sites": "Sites",
    "routes": "Routes",
    "fronts": "Front exposure",
    "cash": "Dirty cash held",
    "press": "Press attention",
    OTHER: "Other (each under 5%)",
}
# The press record's "seizures" and "contested" read differently from a route's or person's.
PRESS_LABELS: Final[dict[str, str]] = {
    "seizures": "Value lost in named seizures",
    "contested": "Plazas newly contested",
}


@dataclass(frozen=True, slots=True)
class HeatShare:
    key: str
    label: str
    pct: int  # in 5% steps


def shares(
    parts: list[tuple[str, int]], labels: dict[str, str] | None = None
) -> tuple[HeatShare, ...]:
    """Each part's share of the total in 5% steps, largest first (ties by key); parts under
    5% gathered as "other". Before rounding the shares sum to 100%."""
    labels = {**SOURCE_LABELS, **(labels or {})}
    total = sum(max(0, v) for _k, v in parts)
    if total <= 0:
        return ()
    big: list[tuple[str, int]] = []
    other = 0
    for key, v in parts:
        if v <= 0:
            continue
        if v * 100 < STEP * total:
            other += v
        else:
            big.append((key, v))
    if other > 0:
        big.append((OTHER, other))
    out = [
        HeatShare(k, labels.get(k, k), STEP * ((v * 100 * 2 + STEP * total) // (2 * STEP * total)))
        for k, v in big
    ]
    out = [s for s in out if s.pct > 0]
    return tuple(sorted(out, key=lambda s: (-s.pct, s.key == OTHER, s.key)))


def trend(terms: HeatBalance, now: int, before: int) -> Trend:
    if now > before + terms.steady_bp:
        return "rising"
    if now < before - terms.steady_bp:
        return "falling"
    return "steady"


@view(source=HeatRecord)
@dataclass(frozen=True, slots=True)
class HeatRecordView:
    level: str
    target_id: int
    name: str
    band: str
    month: Trend
    year: Trend
    shares: tuple[HeatShare, ...]


@dataclass(frozen=True, slots=True)
class HottestView:
    level: str
    target_id: int
    name: str
    band: str


@view(source=Heat)
@dataclass(frozen=True, slots=True)
class OrganisationHeatView:
    band: str
    month: Trend
    year: Trend
    shares: tuple[HeatShare, ...]
    hottest: tuple[HottestView, ...]  # the hottest person, site and route, where there is one


@dataclass(frozen=True, slots=True)
class PlazaHeatView:
    plaza_id: int
    name: str
    band: str
    shares: tuple[HeatShare, ...]


@dataclass(frozen=True, slots=True)
class HeatScreenView:
    organisation: OrganisationHeatView
    press: HeatRecordView
    people: tuple[HeatRecordView, ...]
    sites: tuple[HeatRecordView, ...]
    routes: tuple[HeatRecordView, ...]
    plazas: tuple[PlazaHeatView, ...]


def record_view(state: CoreState, data: GameData, record: HeatRecord) -> HeatRecordView:
    terms = data.balance.heat
    value = record.value()
    labels = PRESS_LABELS if record.level == "press" else None
    return HeatRecordView(
        level=record.level,
        target_id=record.target_id,
        name=subject_name(state, data, record),
        band=band_name(terms, value),
        month=trend(terms, value, record.prev_bp),
        year=trend(terms, value, record.mean_bp),
        shares=shares([(p.source, p.bp) for p in record.parts], labels),
    )


def _hottest(state: CoreState, data: GameData, heat: Heat, level: str) -> HottestView | None:
    records = heat.of_level(level)
    if not records:
        return None
    top = max(records, key=lambda r: (r.value(), -r.target_id))
    return HottestView(
        level,
        top.target_id,
        subject_name(state, data, top),
        band_name(data.balance.heat, top.value()),
    )


def organisation_view(
    state: CoreState, data: GameData, balances: LedgerBalances, ov: OrgView | None = None
) -> OrganisationHeatView:
    """The organisation's band and trend come from the heat phase's figure (the month's); its
    shares from the terms now."""
    terms = data.balance.heat
    heat = state.sub(Heat)
    org = organisation_terms(state, data, dirty_cash_of(balances), ov)
    hottest = tuple(
        h
        for h in (_hottest(state, data, heat, lv) for lv in ("person", "site", "route"))
        if h is not None
    )
    return OrganisationHeatView(
        band=band_name(terms, heat.org_bp),
        month=trend(terms, heat.org_bp, heat.org_prev_bp),
        year=trend(terms, heat.org_bp, heat.org_mean_bp),
        shares=shares(list(org.items())),
        hottest=hottest,
    )


def plaza_views(
    state: CoreState, data: GameData, ov: OrgView | None = None
) -> tuple[PlazaHeatView, ...]:
    terms = data.balance.heat
    out = []
    for pid, t in plaza_heat_terms(state, data, ov).items():
        plaza = plaza_by_id(data, pid)
        assert plaza is not None
        out.append(
            PlazaHeatView(
                pid, plaza.name, band_name(terms, t.value(terms)), shares(list(t.parts(terms)))
            )
        )
    return tuple(out)


def plaza_view(state: CoreState, data: GameData, plaza_id: int) -> PlazaHeatView:
    found = next((p for p in plaza_views(state, data) if p.plaza_id == plaza_id), None)
    if found is None:
        raise PlazaNotFoundError(f"plaza {plaza_id} is not held or claimed: it has no heat")
    return found


def plaza_bands(state: CoreState, data: GameData, ov: OrgView | None = None) -> dict[int, str]:
    terms = data.balance.heat
    return {
        pid: band_name(terms, t.value(terms))
        for pid, t in plaza_heat_terms(state, data, ov).items()
    }


def record_of(state: CoreState, level: str, target_id: int) -> HeatRecord:
    record = state.sub(Heat).record(level, target_id)
    if record is None:
        raise HeatNotFoundError(f"no {level} heat for {target_id}")
    return record


def explain_record(state: CoreState, data: GameData, level: str, target_id: int) -> HeatRecordView:
    return record_view(state, data, record_of(state, level, target_id))


def press_view(state: CoreState, data: GameData) -> HeatRecordView:
    record = state.sub(Heat).record("press", PRESS_ID) or HeatRecord("press", PRESS_ID)
    return record_view(state, data, record)


def band_of_record(state: CoreState, data: GameData, level: str, target_id: int) -> str:
    return band_name(data.balance.heat, state.sub(Heat).value(level, target_id))


def heat_screen(state: CoreState, data: GameData, balances: LedgerBalances) -> HeatScreenView:
    heat = state.sub(Heat)
    ov = org_view(state)

    def table(level: str) -> tuple[HeatRecordView, ...]:
        return tuple(record_view(state, data, r) for r in heat.of_level(level))

    return HeatScreenView(
        organisation=organisation_view(state, data, balances, ov),
        press=press_view(state, data),
        people=table("person"),
        sites=table("site"),
        routes=table("route"),
        plazas=plaza_views(state, data, ov),
    )


@dataclass(frozen=True, slots=True)
class HeatSummary:
    """The Overview's heat: the organisation's band and month trend, and the press band."""

    organisation: OrganisationHeatView
    press: HeatRecordView


def heat_summary(state: CoreState, data: GameData, balances: LedgerBalances) -> HeatSummary:
    return HeatSummary(organisation_view(state, data, balances), press_view(state, data))


def person_heat(state: CoreState, data: GameData, person_id: int) -> HeatRecordView | None:
    record = state.sub(Heat).record("person", person_id)
    return None if record is None else record_view(state, data, record)
