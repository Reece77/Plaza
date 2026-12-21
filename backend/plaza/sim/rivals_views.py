"""What the player sees of rivals (PL-M7a sub-task 13): the Rivals table, an organisation's
page, World news and History (SC-0008).

Views carry bands, ranges, names and dates only. A rival's true strength, cash, heat, morale,
intel, personality weights and its figures' leadership and confidence never reach a view:
strength is a band range (one band either side until PL-M7b's intel narrows it), size a band
word, a figure's leadership a band word, relations a word.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from simcore.kernel.hidden import view
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.errors import RivalNotFoundError
from plaza.sim.research.state import Research
from plaza.sim.rivals import members_band
from plaza.sim.rivals_holdings import BANDS, strength_band
from plaza.sim.rivals_state import HistoryRow, Rival, RivalMove, Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory_state import Territory

LAST_MOVES: Final = 3  # tunable-exempt: moves shown on a Rivals row
LEADERSHIP_BANDS: Final = ("uncertain", "steady", "able", "formidable")
LEADERSHIP_LINES: Final = (8.0, 12.0, 16.0)  # tunable-exempt: display band edges (1-20)
RELATION_WORDS: Final = ("hostile", "cold", "neutral", "warm", "friendly")
RELATION_LINES: Final = (-60, -20, 20, 60)  # tunable-exempt: display band edges (-100..100)


@dataclass(frozen=True, slots=True)
class MoveView:
    id: int
    turn: int
    rival_id: int
    action: str
    target_kind: str
    target_id: int
    line: str


def move_view(m: RivalMove) -> MoveView:
    return MoveView(m.id, m.turn, m.rival_id, m.action, m.target_kind, m.target_id, m.line)


@dataclass(frozen=True, slots=True)
class StrengthRange:
    low: str  # a band name: weak, fair, strong, dominant
    high: str


@view(source=Rival)
@dataclass(frozen=True, slots=True)
class RivalRowView:
    id: int
    name: str
    kind: str
    status: str
    personality: str  # its label; never its weights
    leader: str
    size_band: str
    strength: StrengthRange
    plazas: tuple[int, ...]  # held, by id
    claims: tuple[int, ...]
    products: tuple[str, ...]  # product names it makes
    last_moves: tuple[MoveView, ...]


@dataclass(frozen=True, slots=True)
class FigureView:
    person_id: int
    name: str
    role: str
    leadership: str  # a band word


@dataclass(frozen=True, slots=True)
class PlazaRef:
    plaza_id: int
    name: str
    claim: bool


@dataclass(frozen=True, slots=True)
class RouteRef:
    route_id: int
    name: str
    through: tuple[str, ...]  # the player's plazas on its path


@dataclass(frozen=True, slots=True)
class HistoryView:
    org_id: int
    year: int
    name: str
    plazas: int
    members_band: str
    products: tuple[str, ...]
    wars: int
    alliances: int


@dataclass(frozen=True, slots=True)
class ResearchBandView:
    """PL-M11: how far a rival has researched in a branch, as a word (SC-0008: what it knows,
    and its progress, stay hidden)."""

    branch: str  # the branch's label
    band: str  # none, some or much


RESEARCH_BANDS: Final = ("none", "some", "much")


@view(source=Rival)
@dataclass(frozen=True, slots=True)
class RivalPageView:
    row: RivalRowView
    summary: str  # its personality's summary
    founded_turn: int
    figures: tuple[FigureView, ...]
    territory: tuple[PlazaRef, ...]
    routes_through_player: tuple[RouteRef, ...]
    relation: str  # with the player, a word
    history: tuple[HistoryView, ...]
    research: tuple[ResearchBandView, ...] = ()  # PL-M11: a band per branch, never a node


def _band(value: float, lines: tuple[float, ...] | tuple[int, ...], words: tuple[str, ...]) -> str:
    return words[sum(value >= line for line in lines)]


def research_bands(state: CoreState, data: GameData, rival: Rival) -> tuple[ResearchBandView, ...]:
    """A band per branch a rival can research (those with a node that reaches a rival)."""
    known = state.sub(Research).known_of(rival.id, rival=True)
    lines = data.balance.research.rival_band_lines
    tree = data.research
    branch_of = {k.node: n.branch for k in known if (n := tree.by_key(k.node)) is not None}
    return tuple(
        ResearchBandView(
            b.label,
            _band(sum(1 for br in branch_of.values() if br == b.key), lines, RESEARCH_BANDS),
        )
        for b in tree.branches
        if any(n.rival_key is not None for n in tree.of_branch(b.key))
    )


def strength_range(data: GameData, rival: Rival) -> StrengthRange:
    band = strength_band(data.balance.rivals, rival)
    return StrengthRange(BANDS[max(band - 1, 0)], BANDS[min(band + 1, len(BANDS) - 1)])


def _product_names(data: GameData, rival: Rival) -> tuple[str, ...]:
    names = {p.key: p.name for p in data.products.products}
    return tuple(names.get(p, p) for p, n in rival.capacity if n > 0)


def _personality(data: GameData, key: str) -> tuple[str, str]:
    p = next((p for p in data.rivals.personalities if p.key == key), None)
    return (key, "") if p is None else (p.label, p.summary)


def row_view(state: CoreState, data: GameData, rival: Rival) -> RivalRowView:
    moves = [m for m in state.sub(Rivals).news if m.rival_id == rival.id][-LAST_MOVES:]
    return RivalRowView(
        id=rival.id,
        name=rival.name,
        kind=rival.kind,
        status=rival.status,
        personality=_personality(data, rival.personality)[0],
        leader=rival.figures[0].name if rival.figures else "",
        size_band=members_band(rival.members),
        strength=strength_range(data, rival),
        plazas=rival.held_ids(),
        claims=tuple(h.plaza_id for h in rival.holdings if h.claim),
        products=_product_names(data, rival),
        last_moves=tuple(move_view(m) for m in reversed(moves)),
    )


def rivals_view(state: CoreState, data: GameData) -> tuple[RivalRowView, ...]:
    """Every rival organisation, by id (collapsed ones too, marked)."""
    return tuple(row_view(state, data, r) for r in state.sub(Rivals).rivals)


def _history(rows: tuple[HistoryRow, ...]) -> tuple[HistoryView, ...]:
    return tuple(
        HistoryView(h.org_id, h.year, h.name, h.plazas, h.members_band, h.products, h.wars,
                    h.alliances)
        for h in rows
    )  # fmt: skip


def rival_page(state: CoreState, data: GameData, rival_id: int) -> RivalPageView:
    rivals = state.sub(Rivals)
    rival = rivals.rival(rival_id)
    if rival is None:
        raise RivalNotFoundError(f"no rival organisation {rival_id}")
    names = {p.id: p.name for p in data.plazas.plazas}
    keys = {p.key: p.id for p in data.plazas.plazas}
    held = set(state.sub(Territory).held_ids())
    routes = []
    for rid in rival.routes:
        route = data.routes.route(rid)
        if route is None:
            continue
        through = tuple(names[keys[k]] for k in route.path if keys.get(k) in held)
        if through:
            routes.append(RouteRef(route.id, route.name, through))
    _label, summary = _personality(data, rival.personality)
    return RivalPageView(
        row=row_view(state, data, rival),
        summary=summary,
        founded_turn=rival.founded_turn,
        figures=tuple(
            FigureView(
                f.person_id, f.name, f.role, _band(f.leadership, LEADERSHIP_LINES, LEADERSHIP_BANDS)
            )
            for f in rival.figures
        ),
        territory=tuple(
            PlazaRef(h.plaza_id, names.get(h.plaza_id, str(h.plaza_id)), h.claim)
            for h in rival.holdings
        ),
        routes_through_player=tuple(routes),
        relation=_band(rival.relation(PLAYER_ORG_ID), RELATION_LINES, RELATION_WORDS),
        history=_history(tuple(h for h in rivals.history if h.org_id == rival.id)),
        research=research_bands(state, data, rival),
    )


def news_view(
    state: CoreState, org_id: int | None = None, action: str | None = None
) -> tuple[MoveView, ...]:
    """World news, newest first, filtered by organisation and kind of move."""
    rows = [
        m
        for m in state.sub(Rivals).news
        if (org_id is None or m.rival_id == org_id) and (action is None or m.action == action)
    ]
    return tuple(move_view(m) for m in reversed(rows))


def history_view(state: CoreState) -> tuple[HistoryView, ...]:
    """Every organisation's December rows (the player's too), by year then organisation."""
    return _history(state.sub(Rivals).history)
