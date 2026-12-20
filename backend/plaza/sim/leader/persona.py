"""The leader's persona (PL-M18 sub-task 4; ADR PL-0021 section 3). Ported as PATTERN from
Partner Track `backend/ptk/sim/founder/persona.py` at `0bf57f6` and Tech Startup Tycoon
`docs/formulas.md` 32.4, in Plaza's four traits.

Each month, before the month's sources, every trait drifts `persona.drift` points back toward
`persona.start`. Then each source in `leader.yaml` whose condition holds adds its points to its
trait, up to its yearly cap (the campaign year counts from January). The conditions read only
the player's own settings and shown outcomes. A trait at `persona.threshold` or above applies
its effects (`effects`), as nudges on shown quantities: holders' confidence, the control of held
plazas, the leader's own heat. Nothing here draws.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from typing import Final

from simcore.state import CoreState

from plaza.sim.conflict_state import Conflict
from plaza.sim.council import year_of
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.heat import band_of
from plaza.sim.heat_state import Heat
from plaza.sim.leader.config import TRAIT_MAX, TRAITS
from plaza.sim.leader.state import Cause, LeaderLife
from plaza.sim.members import Members
from plaza.sim.recruitment import Recruitment
from plaza.sim.state import PLAYER_ORG_ID

BP: Final = 10_000  # tunable-exempt: basis points in one
SEVERE: Final = 3  # tunable-exempt: the heat band index of "severe"
LEFT_BY_CHOICE: Final = ("expelled",)  # tunable-exempt: departures the leader chose


def drift(value: float, start: float, step: float) -> float:
    """`value` moved `step` toward `start`, never past it."""
    if value > start:
        return max(start, value - step)
    return min(start, value + step)


def conditions(state: CoreState, data: GameData, life: LeaderLife) -> tuple[str, ...]:
    """The source kinds whose condition holds this month, in `SOURCE_KINDS` order."""
    held: list[str] = []
    council = state.sub(Council)
    start_rate = data.balance.council.tribute.start_rate_bp
    if council.started and council.rate_bp > start_rate:
        held.append("harsh_tribute")
    if council.started and 0 < council.rate_bp < start_rate:
        held.append("fair_tribute")
    turn = state.turn
    members = state.sub(Members)
    if any(
        e.end_turn == turn and e.end_reason in LEFT_BY_CHOICE
        for e in members.employments
        if e.entity_id == PLAYER_ORG_ID
    ):
        held.append("members_expelled")
    policy = state.sub(Recruitment).pay_policy
    if policy.mode == "lag":
        held.append("pay_below_market")
    if policy.mode == "lead":
        held.append("pay_above_market")
    wars = state.sub(Conflict).wars_of(PLAYER_ORG_ID)
    if any(w.attacker == PLAYER_ORG_ID for w in wars):
        held.append("war_started")
    if life.lifestyle == "lavish":
        held.append("lavish_living")
    if life.lifestyle == "modest":
        held.append("modest_living")
    from plaza.sim.books_state import Books

    if any(f.planned_cents > f.last_plausible_cents > 0 for f in state.sub(Books).fronts):
        held.append("over_plausible")
    heat = state.sub(Heat)
    terms = data.balance.heat
    if heat.started and band_of(terms, heat.org_bp) >= SEVERE:
        held.append("org_heat_severe")
    if heat.started and band_of(terms, heat.value("person", life.person_id)) == 0:
        held.append("low_personal_heat")
    return tuple(held)


def add_points(
    data: GameData, life: LeaderLife, turn: int, source: str, points: float
) -> LeaderLife:
    """`points` of `source` added to its trait, within the source's yearly cap; the cause is
    kept for the Leader screen."""
    sdef = data.leader.source(source)
    if sdef is None or points <= 0:
        return life
    room = max(0.0, sdef.cap - life.year_total(source))
    added = min(points, room, TRAIT_MAX - life.trait(sdef.trait))
    if added <= 0:
        return life
    totals = dict(life.year_points)
    totals[source] = totals.get(source, 0.0) + added
    kept = data.balance.leader.persona.causes_kept
    causes = (*life.causes, Cause(turn, sdef.trait, source, round(added, 4)))[-kept:]
    return replace(
        life.with_trait(sdef.trait, life.trait(sdef.trait) + added),
        year_points=tuple(sorted(totals.items())),
        causes=causes,
    )


def persona_month(state: CoreState, data: GameData, life: LeaderLife) -> LeaderLife:
    """Drift, then the month's sources (TST formulas.md 32.4)."""
    pb = data.balance.leader.persona
    turn = state.turn
    year = year_of(state)
    if life.year != year:
        life = replace(life, year=year, year_points=())
    for t in TRAITS:
        life = life.with_trait(t, drift(life.trait(t), pb.start, pb.drift))
    for kind in conditions(state, data, life):
        sdef = data.leader.source(kind)
        if sdef is not None:
            life = add_points(data, life, turn, kind, sdef.points)
    return life


def at_threshold(data: GameData, life: LeaderLife) -> tuple[str, ...]:
    """The traits whose effects apply this month."""
    threshold = data.balance.leader.persona.threshold
    return tuple(t for t in TRAITS if life.trait(t) >= threshold)


def top_trait(data: GameData, life: LeaderLife) -> str | None:
    """The trait the leader is known by: the highest, once it leads the next by `top_lead`."""
    ranked = sorted(((life.trait(t), t) for t in TRAITS), reverse=True)
    (first, key), (second, _) = ranked[0], ranked[1]
    return key if first - second >= data.balance.leader.persona.top_lead else None


def effect_sizes(data: GameData, life: LeaderLife) -> dict[str, float]:
    """The month's effects by kind (confidence points, control and heat basis points)."""
    out: dict[str, float] = {}
    active = set(at_threshold(data, life))
    for e in data.leader.effects:
        if e.trait in active:
            out[e.effect] = out.get(e.effect, 0.0) + e.size
    return out


def inherit(data: GameData, parent: LeaderLife, child: LeaderLife) -> LeaderLife:
    """An heir's traits at the start of their term (TST formulas.md 45.5)."""
    pb = data.balance.leader.persona
    for t in TRAITS:
        child = child.with_trait(t, pb.start + pb.inherit_share * (parent.trait(t) - pb.start))
    return child


def causes_of(life: LeaderLife, trait: str) -> Iterable[Cause]:
    return (c for c in life.causes if c.trait == trait)
