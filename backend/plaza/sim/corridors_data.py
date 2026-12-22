"""PL-M14's map of regions (ADR PL-0015): `data/corridors.yaml`.

- A **region** is a corridor or a market region. The northern corridor is the base: its plazas
  and edges are v1's `plazas.yaml`, its routes and import lanes v1's `routes.yaml`, neither
  changed here. Every other region lists its own plazas and the edges between them.
- A **join** is an edge between two regions, by sea (port to port) or by land.
- `RegionMap.live` is the base map with the plazas of the regions entered, and the joins
  between them; `RegionMap.world` is the whole map. `GameData.plazas` is the live map (v1's
  until a region is entered) and `GameData.world` the whole one.
- `routes` and `lanes` are the catalogue's additions, through or into other regions.
  `GameData.routes` stays v1's (what rivals 0-4 and v1's players choose from);
  `GameData.catalogue` holds both.

Real geography at region, port and crossing level only (PL-0008); every number is a
balance-tuned fiction, tagged in the file.
"""

from __future__ import annotations

from typing import Final, Literal, Self

from pydantic import Field, model_validator

from plaza.sim.world_data import (
    Country,
    Edge,
    ImportLane,
    Plaza,
    PlazaMap,
    RouteDef,
    Routes,
    _Strict,
)

type RegionKind = Literal["corridor", "market"]
type JoinBy = Literal["sea", "land"]

BP: Final = 10_000  # tunable-exempt: basis points of a whole
BASE_REGION: Final = 1  # tunable-exempt: the northern corridor's id, v1's whole map


class HolderDef(_Strict):
    """A rival organisation of the region: its size template (rivals.yaml) with no product
    capacity, its home plaza and its share of the ground at the start."""

    size: str
    home: str
    share_bp: int = Field(gt=0, le=BP)


class ProducerDef(_Strict):
    """One of PL-M7c's producers, with its share of the region at the start. On the map it
    holds plazas of its own country only."""

    producer_id: int = Field(gt=0)
    country: Country
    size: str
    personality: str
    home: str
    share_bp: int = Field(gt=0, le=BP)


class Presence(_Strict):
    """The agency's presence in a region against the northern corridor's (10,000): it scales
    the seizure odds of cargo through the region. `years` overrides `base_bp`; a year past
    the last listed keeps the last."""

    base_bp: int = Field(gt=0)
    years: dict[int, int] = Field(default_factory=dict)

    def in_year(self, year: int) -> int:
        past = [y for y in self.years if y <= year]
        return self.years[max(past)] if past else self.base_bp


class FlowTerms(_Strict):
    """What a region does while the player is not in it, and what its ground is worth."""

    traffic_income_cents: int = Field(ge=0)  # a month, to a rival holding a plaza there
    toll_factor_bp: int = Field(gt=0)  # times logistics.toll_bp, at each plaza passed
    presence: Presence
    holders: tuple[HolderDef, ...] = Field(min_length=1)
    producers: tuple[ProducerDef, ...] = ()

    @model_validator(mode="after")
    def _shares(self) -> Self:
        if sum(h.share_bp for h in self.holders) + sum(p.share_bp for p in self.producers) > BP:
            raise ValueError("the holders' shares pass the whole region")
        return self


class Region(_Strict):
    id: int = Field(gt=0)
    key: str
    name: str
    kind: RegionKind
    plazas: tuple[Plaza, ...] = ()  # empty for the base: plazas.yaml
    edges: tuple[Edge, ...] = ()
    flow: FlowTerms | None = None  # none for the base


class Join(_Strict):
    a: str
    b: str
    by: JoinBy


class CorridorsFile(_Strict):
    regions: tuple[Region, ...] = Field(min_length=1)
    joins: tuple[Join, ...] = ()
    routes: tuple[RouteDef, ...] = ()
    lanes: tuple[ImportLane, ...] = ()

    @model_validator(mode="after")
    def _regions(self) -> Self:
        ids = [r.id for r in self.regions]
        if ids != list(range(BASE_REGION, BASE_REGION + len(ids))):
            raise ValueError("regions must be listed in id order from 1, without gaps")
        keys = [r.key for r in self.regions]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate region key")
        if self.regions[0].plazas or self.regions[0].edges:
            raise ValueError("the base region's plazas and edges are plazas.yaml's")
        for r in self.regions[1:]:
            own = {p.key for p in r.plazas}
            if not own or r.flow is None:
                raise ValueError(f"region {r.key} needs plazas and a flow")
            homes = [h.home for h in r.flow.holders] + [p.home for p in r.flow.producers]
            if len(set(homes)) != len(homes) or not set(homes) <= own:
                raise ValueError(f"region {r.key}: homes must be different plazas of its own")
            country = {p.key: p.country for p in r.plazas}
            for p in r.flow.producers:
                if country[p.home] != p.country:
                    raise ValueError(f"region {r.key}: producer {p.producer_id} is not at home")
            for e in r.edges:
                if e.a not in own or e.b not in own:
                    raise ValueError(f"region {r.key}: edge {e.a}-{e.b} leaves it: use a join")
        return self

    def region(self, region_id: int) -> Region | None:
        return next((r for r in self.regions if r.id == region_id), None)


class RegionMap:
    """The base map and the regions, merged. Built once for a `GameData` and read only."""

    __slots__ = ("_base", "_file", "_live", "_neighbours", "region_of")

    def __init__(self, base: PlazaMap, file: CorridorsFile) -> None:
        self._base, self._file = base, file
        self._live: dict[frozenset[int], PlazaMap] = {}
        self._neighbours: dict[int, tuple[int, ...]] | None = None
        self.region_of: dict[int, int] = {p.id: BASE_REGION for p in base.plazas}
        for r in file.regions:
            self.region_of.update({p.id: r.id for p in r.plazas})

    def live(self, entered: frozenset[int]) -> PlazaMap:
        """v1's map with the entered regions' plazas and edges, and the joins inside it."""
        if not entered:
            return self._base
        found = self._live.get(entered)
        if found is None:
            regions = [r for r in self._file.regions if r.id in entered]
            plazas = (*self._base.plazas, *(p for r in regions for p in r.plazas))
            keys = {p.key for p in plazas}
            joins = [Edge(a=j.a, b=j.b) for j in self._file.joins if {j.a, j.b} <= keys]
            found = PlazaMap(
                zones=self._base.zones,
                plazas=tuple(sorted(plazas, key=lambda p: p.id)),
                edges=(*self._base.edges, *(e for r in regions for e in r.edges), *joins),
            )
            self._live[entered] = found
        return found

    @property
    def world(self) -> PlazaMap:
        return self.live(frozenset(r.id for r in self._file.regions if r.id != BASE_REGION))

    def neighbours(self, plaza_id: int) -> tuple[int, ...]:
        """A plaza's neighbours on the whole map, by id: what the player may claim from."""
        if self._neighbours is None:
            world = self.world
            ids = {p.key: p.id for p in world.plazas}
            self._neighbours = {
                ids[k]: tuple(sorted(ids[n] for n in near))
                for k, near in world.neighbours().items()
            }
        return self._neighbours.get(plaza_id, ())


def catalogue(base: Routes, file: CorridorsFile) -> Routes:
    """v1's routes and import lanes with the corridors' own."""
    if not file.routes and not file.lanes:
        return base
    return Routes(
        methods=base.methods,
        routes=(*base.routes, *file.routes),
        import_lanes=(*base.import_lanes, *file.lanes),
    )


def join_problems(base: PlazaMap, file: CorridorsFile) -> list[str]:
    """Every join links two regions' plazas; a sea join links two ports; no plaza id or key is
    used twice (the merged map's own checks cover the edges and the graph)."""
    problems: list[str] = []
    where = {p.key: BASE_REGION for p in base.plazas}
    plazas = {p.key: p for p in base.plazas}
    for r in file.regions:
        for p in r.plazas:
            if p.key in where:
                problems.append(f"corridors: plaza {p.key!r} is listed twice")
            where[p.key], plazas[p.key] = r.id, p
    for j in file.joins:
        unknown = [k for k in (j.a, j.b) if k not in where]
        if unknown:
            problems.append(f"join {j.a}-{j.b}: unknown plaza {unknown[0]!r}")
            continue
        if where[j.a] == where[j.b]:
            problems.append(f"join {j.a}-{j.b}: both ends are in one region")
        if j.by == "sea" and {plazas[j.a].kind, plazas[j.b].kind} != {"port"}:
            problems.append(f"join {j.a}-{j.b}: a sea join links two ports")
    return problems


# --- balance.yaml `corridors` ------------------------------------------------------------------


class FlowMonth(_Strict):
    """An unentered region's month on row 47: the traffic index and the holders' shares."""

    traffic_noise_bp: int = Field(ge=0)
    traffic_pull_bp: int = Field(ge=0, le=BP)
    traffic_range_bp: tuple[int, int]
    share_noise_bp: int = Field(ge=0)
    share_pull_bp: int = Field(ge=0, le=BP)
    share_min_bp: int = Field(ge=0)
    traffic_lines_bp: tuple[int, int]  # the words the player reads: quiet, usual, busy
    presence_lines_bp: tuple[int, int]  # light, usual, heavy


class EntryTerms(_Strict):
    """A flow becomes holdings: control and loyalty from the holder's share."""

    control_base_bp: int = Field(ge=0, le=BP)
    control_share_bp: int = Field(ge=0, le=BP)  # added at a share of the whole region
    loyalty_base_bp: int = Field(ge=0, le=BP)
    loyalty_share_bp: int = Field(ge=0, le=BP)


class ProducerTerms(_Strict):
    """After the Andean region is entered (PL-M7c's offers are v1's until then)."""

    cultivation: dict[str, dict[int, int]]  # country -> year -> index, 2016 = 100
    passed_on_bp: int = Field(ge=0, le=BP)  # a gone producer's supply the others share
    relation_price_bp: int = Field(ge=0, le=BP)  # taken off the price at relation 100
    refuse_relation: int = Field(ge=-100, le=0)  # at or under it, no offer


class ProjectionTerms(_Strict):
    """War outside a side's home region (PL-0010's strength times this)."""

    away_bp: int = Field(gt=0, le=BP)
    port_bp: int = Field(gt=0, le=BP)  # with a held plaza at a join into the region


class DiplomacyTerms(_Strict):
    offer_bp: int = Field(ge=0, le=BP)  # each January, for each rival that would ally
    offer_relation: int = Field(ge=-100, le=100)
    open_months: int = Field(gt=0)
    ally_toll_bp: int = Field(ge=0, le=BP)  # an ally's toll on the player's cargo


class CorridorsBalance(_Strict):
    flow: FlowMonth
    entry: EntryTerms
    producers: ProducerTerms
    projection: ProjectionTerms
    diplomacy: DiplomacyTerms
