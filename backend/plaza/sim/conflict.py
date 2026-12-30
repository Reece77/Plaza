"""Conflict (PL-M7b sub-tasks 16-20; ADR PL-0010): wars between organisations over contested
plazas, resolved monthly in the `conflict` phase after `rivals`.

Strength (section 2; question 12), per side and contested plaza:
`S = (sum of members working it x role weight x security / 10 x morale factor + spending
term + allies' committed share) x (1 + counter-intelligence + intel on the other side)`.
For the player, security is each member's revealed midpoint and morale its shown band's
midpoint, so Explain is exact without exposing a hidden value. A rival's side is computed from
its pools (its true values) and shown as a range.

The monthly shift (section 3): each active war in id order draws on one generator (`war`,
key `(war_id,)`); each contested plaza in id order gets `delta = k x intensity x (Sa - Sb) /
(Sa + Sb) + noise`, applied to the holder's control as a `war_shift` effect. The war's
intensity is the hotter side's (brief decision). At control 0 the plaza changes hands.

Then each side's cost posts (dirty cash; a rival's through its month's summary entry), members
are lost on each side through `member_loss`, heat and press rise through `add_heat`, local
loyalty falls through `plaza_loyalty`. Wars end by truce, exhaustion, collapse, the agency's
pressure or when nothing is left to contest.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Final

import numpy as np
from simcore.interfaces import Effect
from simcore.kernel.calendar import MONTHS_PER_YEAR
from simcore.kernel.ledger import LedgerEntry, LedgerLine, account_balance
from simcore.kernel.log import LogItem, ParamValue, inbox_item
from simcore.kernel.rng import RngFactory
from simcore.org.seats import shown_score
from simcore.state import CoreState

from plaza.sim.abroad import target_rows
from plaza.sim.agency_data import STAGES
from plaza.sim.agency_state import TARGETED, Enforcement
from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.conflict_data import BP, ConflictBalance
from plaza.sim.conflict_effects import MEMBER_LOSS, WAR_SHIFT, conflict_effects
from plaza.sim.conflict_state import (
    AGENCY,
    ATTACKER,
    COLLAPSE,
    DEFENDER,
    EXHAUSTION,
    TAKEN,
    TRUCE,
    WITHDRAWN,
    Alliance,
    Betrayal,
    Conflict,
    Front,
    PendingTruce,
    SideTotals,
    TruceRecord,
    War,
)
from plaza.sim.corridor_politics import projection_bp
from plaza.sim.data_models import GameData
from plaza.sim.effects import PLAZA_LOYALTY, heat_effect
from plaza.sim.heat_state import PRESS_ID, Heat
from plaza.sim.members import Members
from plaza.sim.rivals_data import INTENSITIES
from plaza.sim.rivals_state import COLLAPSED, Holding, Rival, RivalMove, Rivals
from plaza.sim.sitdowns.state import TOLL, Sitdowns
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory_state import PlazaHold, Territory

CONFLICT_COSTS: Final = "D5960_conflict"
SOURCE: Final = "conflict"  # the heat and press source
TRUCE_KEY: Final = 1  # tunable-exempt: the second key part of a truce answer's draw
LOSS_KEY: Final = 2  # tunable-exempt: the second key part of a member's loss-order draw
NO_CASH_MONTHS: Final = 99  # tunable-exempt: months of cash shown when a side costs nothing


def war_gen(rng: RngFactory, turn: int, *key: int) -> np.random.Generator:
    """Every war draw (the one call site of `war`): the month keys `(war_id,)`, a truce answer
    `(war_id, TRUCE_KEY, sequence)` and a member's place in the order of the player's losses
    `(war_id, LOSS_KEY, person_id)`, so one war's draws never move another's."""
    return rng.stream(turn, "war", *key)


# --- who holds a contested plaza ------------------------------------------------------------------


def defender_control(state: CoreState, war: War, plaza_id: int) -> int | None:
    """The defender's control of a plaza it holds or claims, or None if it no longer does."""
    if war.defender == PLAYER_ORG_ID:
        hold = state.sub(Territory).hold(plaza_id)
        return None if hold is None else hold.control_bp
    rival = state.sub(Rivals).rival(war.defender)
    if rival is None or not rival.active:
        return None
    holding = rival.holding(plaza_id)
    return None if holding is None else holding.control_bp


# --- strength (sub-task 17) -----------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class MemberTerm:
    person_id: int
    role: str
    role_weight: float
    security: float  # the revealed midpoint
    morale_band: str
    morale_factor: float
    value: float


@dataclass(frozen=True, slots=True)
class Strength:
    """One side's strength on one contested plaza, with its terms (sub-task 23's Explain).
    For a rival, `members_term` comes from its pools (true values): views show a range."""

    org_id: int
    plaza_id: int
    members_term: float
    spending_term: float
    allies_term: float
    counter_intel: float
    intel: float
    committed: int
    working: tuple[int, ...] = ()  # the player's members working it, ascending
    members: tuple[MemberTerm, ...] = ()
    projection_bp: int = BP  # PL-M14: already in `members_term`; under 10,000 far from home

    @property
    def base(self) -> float:
        return self.members_term + self.spending_term + self.allies_term

    @property
    def multiplier(self) -> float:
        return 1.0 + self.counter_intel + self.intel

    @property
    def total(self) -> float:
        return self.base * self.multiplier


def _band_mid(morale: float, edges: tuple[float, ...]) -> tuple[str, float]:
    low, steady, high = edges
    if morale >= high:
        return "high", (high + 100.0) / 2
    if morale >= steady:
        return "steady", (steady + high) / 2
    if morale >= low:
        return "low", (low + steady) / 2
    return "very low", low / 2


def _morale_factor(terms: ConflictBalance, morale: float) -> float:
    floor = terms.strength.morale_floor
    return floor + (1.0 - floor) * max(0.0, min(100.0, morale)) / 100.0


def working_members(state: CoreState, plaza_id: int) -> tuple[int, ...]:
    """The player's active members working a plaza (PL-M3a's rule), ascending."""
    from plaza.sim.structure import org_view
    from plaza.sim.territory import plaza_of_members

    where = plaza_of_members(state.sub(Territory), org_view(state))
    return tuple(sorted(pid for pid, p in where.items() if p == plaza_id))


def counter_intel(state: CoreState, data: GameData) -> float:
    """The head of security's shown score (revealed midpoints) x the weight; 0 if vacant."""
    from simcore.org.seat_models import LeadershipState

    from plaza.sim.structure import HEAD_OF_SECURITY

    holder = state.sub(LeadershipState).holder(PLAYER_ORG_ID, HEAD_OF_SECURITY)
    if holder is None:
        return 0.0
    members = state.sub(Members)
    person = members.person(holder.person_id)
    if person is None:
        return 0.0
    reveal = members.reveal(PLAYER_ORG_ID, person.id)
    weights = data.seats.seat(HEAD_OF_SECURITY).weights
    score = shown_score(person, reveal, weights, 10.5)
    return score * data.balance.conflict.strength.counter_intel_per_point


def _player_members(state: CoreState, data: GameData, plaza_id: int) -> tuple[MemberTerm, ...]:
    from plaza.sim.council import revealed_mid
    from plaza.sim.recruitment import Recruitment

    terms = data.balance.conflict.strength
    members = state.sub(Members)
    morale = {
        ps.person_id: ps.morale
        for ps in state.sub(Recruitment).person_states
        if ps.morale is not None
    }
    edges = tuple(data.balance.morale.band_edges)
    out = []
    for pid in working_members(state, plaza_id):
        person = members.person(pid)
        if person is None:
            continue
        lo, hi = revealed_mid(state, person, "security")
        security = (lo + hi) / 2
        band, mid = _band_mid(morale.get(pid, 50.0), edges)
        factor = _morale_factor(data.balance.conflict, mid)
        weight = terms.role_weights.get(person.role, terms.default_role_weight)
        out.append(
            MemberTerm(pid, person.role, weight, security, band, factor,
                       weight * security / 10.0 * factor)
        )  # fmt: skip
    return tuple(out)


def rival_committed(terms: ConflictBalance, rival: Rival) -> float:
    """A rival's members fighting for one contested plaza: `rival_share_bp` of its members per
    plaza it holds (all of them share it when it holds none)."""
    held = max(1, len(rival.held_ids()))
    return rival.members / held * terms.strength.rival_share_bp / BP


def rival_members_term(terms: ConflictBalance, rival: Rival) -> float:
    """Committed members x their pools' mean (role weight x security / 10) x morale factor."""
    total = rival.members
    if total <= 0:
        return 0.0
    weights = terms.strength.rival_role_weights
    default = terms.strength.default_role_weight
    mean = sum(p.members * weights.get(p.role, default) * p.security / 10.0 for p in rival.pools)
    return rival_committed(terms, rival) * mean / total * _morale_factor(terms, rival.morale)


def _ally_term(state: CoreState, data: GameData, org_id: int, enemy: int) -> float:
    """Allies' committed share: each ally of `org_id` not allied to the enemy commits
    `share_bp` of its strength on one plaza."""
    terms = data.balance.conflict
    conflict = state.sub(Conflict)
    out = 0.0
    for ally in conflict.allies_of(org_id):
        if ally == enemy or conflict.allied(ally, enemy) is not None:
            continue
        if ally == PLAYER_ORG_ID:
            home = state.sub(Territory).home_plaza_id
            base = sum(m.value for m in _player_members(state, data, home))
        else:
            rival = state.sub(Rivals).rival(ally)
            base = 0.0 if rival is None or not rival.active else rival_members_term(terms, rival)
        out += base * terms.alliance.share_bp / BP
    return out


def _projected(members: float, away_bp: int) -> float:
    return members if away_bp == BP else members * away_bp / BP


def strength(state: CoreState, data: GameData, war: War, side: str, plaza_id: int) -> Strength:
    """One side's strength on one contested plaza (the module docstring)."""
    terms = data.balance.conflict
    org = war.attacker if side == ATTACKER else war.defender
    enemy = war.other(org)
    # money-exact: ratio, the side's extra spending in units of `spending_unit_cents` a plaza
    spending = war.spending(side) / terms.strength.spending_unit_cents / max(1, len(war.plazas))
    allies = _ally_term(state, data, org, enemy)
    away = projection_bp(state, data, org, plaza_id)  # PL-M14
    if org == PLAYER_ORG_ID:
        rows = _player_members(state, data, plaza_id)
        return Strength(
            org_id=org,
            plaza_id=plaza_id,
            members_term=_projected(sum(m.value for m in rows), away),
            spending_term=spending,
            allies_term=allies,
            counter_intel=counter_intel(state, data),
            intel=0.0,  # the player gathers no intel on rivals yet (question 9)
            committed=len(rows),
            working=tuple(m.person_id for m in rows),
            members=rows,
            projection_bp=away,
        )
    rival = state.sub(Rivals).rival(org)
    if rival is None or not rival.active:
        return Strength(org, plaza_id, 0.0, 0.0, 0.0, 0.0, 0.0, 0)
    return Strength(
        org_id=org,
        plaza_id=plaza_id,
        members_term=_projected(rival_members_term(terms, rival), away),
        spending_term=spending,
        allies_term=allies,
        counter_intel=0.0,
        intel=terms.strength.intel_weight * rival.intel_on(enemy) / BP,
        committed=round(rival_committed(terms, rival)),
        projection_bp=away,
    )


def war_factor(terms: ConflictBalance, war: War) -> int:
    """The war's intensity factor: the hotter side's."""
    return max(
        terms.intensities[war.attacker_intensity].factor,
        terms.intensities[war.defender_intensity].factor,
    )


def shift_bp(terms: ConflictBalance, factor: int, sa: float, sb: float, noise_bp: int) -> int:
    """The month's shift toward the attacker, before `war_shift`'s clamp."""
    share = 0.0 if sa + sb <= 0 else (sa - sb) / (sa + sb)
    return round(terms.k_bp * factor * share) + noise_bp


# --- money ----------------------------------------------------------------------------------------


def dirty_cash(balances: dict[tuple[int, str, str], int], org_id: int) -> int:
    return account_balance(balances, org_id, DIRTY_CASH)


def monthly_cost(terms: ConflictBalance, war: War, side: str, committed: int) -> int:
    return terms.intensities[war.intensity(side)].cost_cents * committed + war.spending(side)


def months_of_cash(cash: int, cost: int) -> int:
    if cost <= 0:
        return NO_CASH_MONTHS
    return max(0, cash) // cost


def _player_entry(turn: int, amount: int, war_id: int) -> LedgerEntry:
    return LedgerEntry(
        turn,
        PLAYER_ORG_ID,
        f"War {war_id}",
        (LedgerLine(CONFLICT_COSTS, amount), LedgerLine(DIRTY_CASH, -amount)),
        book=DIRTY,
    )


# --- the month ------------------------------------------------------------------------------------


@dataclass
class _Month:
    state: CoreState
    data: GameData
    rng: RngFactory
    balances: dict[tuple[int, str, str], int]
    entries: list[LedgerEntry] = field(default_factory=list)
    logs: list[LogItem] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class ConflictMonth:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def log_item(turn: int, template: str, war_id: int, **params: ParamValue) -> LogItem:
    return inbox_item(turn, PLAYER_ORG_ID, template, link_kind="war", link_id=war_id, **params)


def org_name(state: CoreState, org_id: int) -> str:
    if org_id == PLAYER_ORG_ID:
        from plaza.sim.state import Organisation

        return state.sub(Organisation).name
    rival = state.sub(Rivals).rival(org_id)
    return "A rival" if rival is None else rival.name


def plaza_name(data: GameData, plaza_id: int) -> str:
    plaza = next((p for p in data.world.plazas if p.id == plaza_id), None)
    return "a plaza" if plaza is None else plaza.name


def news(
    state: CoreState, data: GameData, org_id: int, action: str, target: int, line: str
) -> CoreState:
    """A World news line for a rival's side of a war."""
    from plaza.sim.rivals_ai import add_news

    rivals = state.sub(Rivals)
    if rivals.rival(org_id) is None:
        return state
    move = RivalMove(rivals.next_move_id, state.turn, org_id, action, "plaza", target, line)
    return state.with_sub(add_news(rivals, move, data.balance.rivals.news_kept))


def _cap(text: str) -> str:
    return text[0].upper() + text[1:] if text else text


def conflict_month(
    state: CoreState, rng: RngFactory, data: GameData, balances: Mapping[tuple[int, str, str], int]
) -> ConflictMonth:
    """The conflict phase: each active war's month, in id order (module docstring)."""
    if not data.balance.conflict.enabled:
        return ConflictMonth(state, (), ())
    m = _Month(state, data, rng, dict(balances))
    for war in state.sub(Conflict).active_wars():
        _war_month(m, war.id)
    m.state = _expire(m.state)
    return ConflictMonth(m.state, tuple(m.entries), tuple(m.logs))


def _expire(state: CoreState) -> CoreState:
    """Truces past their end are dropped; offers on ended wars lapse."""
    conflict = state.sub(Conflict)
    live = {w.id for w in conflict.active_wars()}
    return state.with_sub(
        replace(
            conflict,
            truces=tuple(t for t in conflict.truces if t.until_turn >= state.turn),
            offers=tuple(o for o in conflict.offers if o.war_id in live),
        )
    )


def _put(m: _Month, war: War) -> None:
    m.state = m.state.with_sub(m.state.sub(Conflict).put_war(war))


def _war(m: _Month, war_id: int) -> War:
    war = m.state.sub(Conflict).war(war_id)
    assert war is not None
    return war


def _war_month(m: _Month, war_id: int) -> None:
    terms = m.data.balance.conflict
    turn = m.state.turn
    gen = war_gen(m.rng, turn, war_id)
    war = _war(m, war_id)
    # 1. plazas the defender no longer holds or claims leave the war
    plazas = tuple(p for p in war.plazas if defender_control(m.state, war, p) is not None)
    war = replace(war, plazas=plazas)
    _put(m, war)
    if not plazas:
        _end(m, war_id, TAKEN)
        return
    # 2. a rival side's intensity by rule, from last month's fronts and its cash
    for side in (ATTACKER, DEFENDER):
        war = _rival_intensity(m, war, side)
    _put(m, war)
    # 3. the fronts
    registry = conflict_effects(m.data)
    factor = war_factor(terms, war)
    fronts: list[Front] = []
    by_side: dict[str, list[Strength]] = {ATTACKER: [], DEFENDER: []}
    for plaza_id in war.plazas:
        sa = strength(m.state, m.data, war, ATTACKER, plaza_id)
        sb = strength(m.state, m.data, war, DEFENDER, plaza_id)
        by_side[ATTACKER].append(sa)
        by_side[DEFENDER].append(sb)
        noise = round(float(gen.normal(0.0, terms.noise_sd_bp)))
        delta = shift_bp(terms, factor, sa.total, sb.total, noise)
        effect = registry.validate(
            Effect.of(WAR_SHIFT, plaza_id, holder=war.defender, delta_bp=-delta)
        )
        applied = -int(dict(effect.params)["delta_bp"])
        m.state = registry.apply(m.state, (effect,))
        control = defender_control(m.state, war, plaza_id)
        assert control is not None
        taken = control <= 0
        fronts.append(
            Front(plaza_id, sa.total, sb.total, noise, applied, control, changed_hands=taken)
        )
    war = replace(_war(m, war_id), fronts=tuple(fronts))
    _put(m, war)
    for front in fronts:
        if front.changed_hands:
            _change_hands(m, war_id, front.plaza_id)
    # 4-6. costs, losses, heat, press and loyalty
    loss_draws = (float(gen.random()), float(gen.random()))
    totals_s = {s: sum(x.total for x in by_side[s]) for s in (ATTACKER, DEFENDER)}
    whole = totals_s[ATTACKER] + totals_s[DEFENDER]
    for i, side in enumerate((ATTACKER, DEFENDER)):
        other = DEFENDER if side == ATTACKER else ATTACKER
        other_share = 0.5 if whole <= 0 else totals_s[other] / whole
        _side_month(m, war_id, side, by_side[side], other_share, factor, loss_draws[i])
    # 7. the month counted
    war = _war(m, war_id)
    war = replace(war, months=war.months + 1)
    _put(m, war)
    m.logs.append(_report(m, war))
    # 8. ends
    offer_u = float(gen.random())
    answer_u = float(gen.random())
    _ends(m, war_id, totals_s, offer_u, answer_u)


def _rival_intensity(m: _Month, war: War, side: str) -> War:
    """A rival raises its intensity a step while its share of strength is under
    `losing_share_bp`, and lowers it a step while its months of cash are short."""
    terms = m.data.balance.conflict
    org = war.attacker if side == ATTACKER else war.defender
    if org == PLAYER_ORG_ID or not war.fronts:
        return war
    rival = m.state.sub(Rivals).rival(org)
    if rival is None:
        return war
    own = sum(f.attacker_strength if side == ATTACKER else f.defender_strength for f in war.fronts)
    total = sum(f.attacker_strength + f.defender_strength for f in war.fronts)
    level = INTENSITIES.index(war.intensity(side))
    if total > 0 and own * BP < terms.ai.losing_share_bp * total:
        level = min(level + 1, len(INTENSITIES) - 1)
    committed = round(rival_committed(terms, rival)) * len(war.plazas)
    cost = monthly_cost(terms, war.with_intensity(side, INTENSITIES[level]), side, committed)
    if months_of_cash(dirty_cash(m.balances, org), cost) < terms.ai.short_cash_months:
        level = max(level - 1, 0)
    return war.with_intensity(side, INTENSITIES[level])


def _side_month(
    m: _Month,
    war_id: int,
    side: str,
    strengths: list[Strength],
    other_share: float,
    factor: int,
    loss_u: float,
) -> None:
    terms = m.data.balance.conflict
    war = _war(m, war_id)
    org = war.attacker if side == ATTACKER else war.defender
    level = terms.intensities[war.intensity(side)]
    committed = sum(s.committed for s in strengths)
    totals = war.totals(side)
    if totals.starting_members == 0:
        totals = replace(totals, starting_members=_org_members(m.state, org))
    # cost: paid from dirty cash, as far as it goes
    cost = monthly_cost(terms, war, side, committed)
    paid = min(cost, max(0, dirty_cash(m.balances, org)))
    if paid > 0:
        if org == PLAYER_ORG_ID:
            m.entries.append(_player_entry(m.state.turn, paid, war_id))
        else:
            rivals = m.state.sub(Rivals)
            rival = rivals.rival(org)
            assert rival is not None
            m.state = m.state.with_sub(rivals.put(rival.add_pending(CONFLICT_COSTS, paid)))
        key = (org, DIRTY_CASH, "USD")
        m.balances[key] = m.balances.get(key, 0) - paid
    # losses: committed x the war's loss rate x the other side's share, rounded by one draw
    war_level = terms.intensities[INTENSITIES[_level_of_factor(terms, factor)]]
    expected = committed * war_level.loss_bp / BP * other_share
    lost = math.floor(expected) + (1 if loss_u < expected - math.floor(expected) else 0)
    lost = _lose(m, war_id, org, lost, strengths)
    # heat, press and loyalty
    heat_added = 0
    press_added = 0
    if org == PLAYER_ORG_ID:
        heat_added, press_added = _player_heat(m, war, side, strengths, level)
    else:
        rivals = m.state.sub(Rivals)
        rival = rivals.rival(org)
        if rival is not None:  # the player's roll-up: members' and the leader's heat at weight
            roll = m.data.balance.heat.organisation
            added = (level.heat_bp * roll.people_bp + level.leader_heat_bp * roll.leader_bp) // BP
            heat = min(BP, rival.heat_bp + added)
            heat_added = heat - rival.heat_bp
            m.state = m.state.with_sub(rivals.put(replace(rival, heat_bp=heat)))
    totals = replace(
        totals,
        cost_cents=totals.cost_cents + paid,
        members_lost=totals.members_lost + lost,
        heat_bp=totals.heat_bp + heat_added,
        press_bp=totals.press_bp + press_added,
    )
    _put(m, _war(m, war_id).with_totals(side, totals))


def _level_of_factor(terms: ConflictBalance, factor: int) -> int:
    return next(i for i, k in enumerate(INTENSITIES) if terms.intensities[k].factor == factor)


def _org_members(state: CoreState, org_id: int) -> int:
    if org_id == PLAYER_ORG_ID:
        return len(state.sub(Members).active_ids(PLAYER_ORG_ID))
    rival = state.sub(Rivals).rival(org_id)
    return 0 if rival is None else rival.members


def _lose(m: _Month, war_id: int, org: int, count: int, strengths: list[Strength]) -> int:
    """`count` members lost through `member_loss`; the player's chosen among those working the
    contested plazas in the order of one keyed draw each `(war_id, LOSS_KEY, person_id)`,
    never the player's person."""
    if count <= 0:
        return 0
    registry = conflict_effects(m.data)
    if org != PLAYER_ORG_ID:
        rival = m.state.sub(Rivals).rival(org)
        if rival is None:
            return 0
        before = rival.members
        m.state = registry.apply(m.state, (Effect.of(MEMBER_LOSS, org, count=count),))
        after = m.state.sub(Rivals).rival(org)
        return before - (0 if after is None else after.members)
    from plaza.sim.cases import arrestable
    from plaza.sim.structure import player_person

    me = player_person(m.state)
    pool = sorted({p for s in strengths for p in s.working if p != me})
    turn = m.state.turn
    order = {p: float(war_gen(m.rng, turn, war_id, LOSS_KEY, p).random()) for p in pool}
    ranked = sorted(pool, key=lambda p: (order[p], p))
    lost = 0
    for pid in ranked:
        if lost >= count:
            break
        if not arrestable(m.state, pid):
            continue
        m.state = registry.apply(m.state, (Effect.of(MEMBER_LOSS, PLAYER_ORG_ID, person_id=pid),))
        lost += 1
    return lost


def _player_heat(
    m: _Month, war: War, side: str, strengths: list[Strength], level: object
) -> tuple[int, int]:
    from plaza.sim.conflict_data import IntensityTerms
    from plaza.sim.structure import player_person

    assert isinstance(level, IntensityTerms)
    registry = conflict_effects(m.data)
    heat = m.state.sub(Heat)
    effects: list[Effect] = []
    added = 0
    for pid in sorted({p for s in strengths for p in s.working}):
        if level.heat_bp and heat.record("person", pid) is not None:
            effects.append(heat_effect("person", pid, SOURCE, level.heat_bp))
            added += level.heat_bp
    me = player_person(m.state)
    if level.leader_heat_bp and heat.record("person", me) is not None:
        effects.append(heat_effect("person", me, SOURCE, level.leader_heat_bp))
        added += level.leader_heat_bp
    press = 0
    if level.press_bp and heat.record("press", PRESS_ID) is not None:
        effects.append(heat_effect("press", PRESS_ID, SOURCE, level.press_bp))
        press = level.press_bp
    if level.loyalty_bp:
        terr = m.state.sub(Territory)
        for plaza_id in war.plazas:
            if terr.hold(plaza_id) is not None:
                effects.append(Effect.of(PLAZA_LOYALTY, plaza_id, delta_bp=level.loyalty_bp))
    m.state = registry.apply(m.state, effects)
    return added, press


# --- changing hands (question 14) -----------------------------------------------------------------


def _change_hands(m: _Month, war_id: int, plaza_id: int) -> None:
    """The defender's control reached 0: the attacker takes the plaza at the capture control,
    contested; the player's sites and fronts there are written off; a lost home plaza moves
    to the lowest-id plaza still held."""
    terms = m.data.balance.conflict
    war = _war(m, war_id)
    turn = m.state.turn
    if war.defender == PLAYER_ORG_ID:
        m.state = _player_loses(m, plaza_id)
    else:
        rivals = m.state.sub(Rivals)
        rival = rivals.rival(war.defender)
        assert rival is not None
        m.state = m.state.with_sub(rivals.put(rival.drop_holding(plaza_id)))
    if war.attacker == PLAYER_ORG_ID:
        terr = m.state.sub(Territory)
        hold = terr.hold(plaza_id)
        if hold is None or hold.claim:
            m.state = m.state.with_sub(terr.put(_captured(m.data, plaza_id, turn)))
    else:
        rivals = m.state.sub(Rivals)
        rival = rivals.rival(war.attacker)
        assert rival is not None
        leader = next((f.person_id for f in rival.figures if f.role == "leader"), 0)
        holding = Holding(
            plaza_id, leader, turn, claim=False,
            control_bp=terms.capture_control_bp, loyalty_bp=terms.capture_loyalty_bp,
        )  # fmt: skip
        m.state = m.state.with_sub(rivals.put(rival.put_holding(holding)))
    war = _war(m, war_id)
    war = replace(
        war,
        plazas=tuple(p for p in war.plazas if p != plaza_id),
        taken=(*war.taken, (plaza_id, war.attacker)),
    )
    _put(m, war)
    name = plaza_name(m.data, plaza_id)
    m.logs.append(
        log_item(turn, "war_plaza_taken", war_id, plaza=name,
                 taker=org_name(m.state, war.attacker), loser=org_name(m.state, war.defender))
    )  # fmt: skip
    for org in (war.attacker, war.defender):
        if org != PLAYER_ORG_ID:
            line = _cap(
                f"{org_name(m.state, war.attacker)} took {name} from "
                f"{org_name(m.state, war.defender)}."
            )
            m.state = news(m.state, m.data, org, "war", plaza_id, line)
            break


def _captured(data: GameData, plaza_id: int, turn: int) -> PlazaHold:
    terms, territory = data.balance.conflict, data.balance.territory
    return PlazaHold(
        plaza_id=plaza_id,
        holder=PLAYER_ORG_ID,
        claim=False,
        control_bp=terms.capture_control_bp,
        loyalty_bp=terms.capture_loyalty_bp,
        contested=True,
        tax_level=territory.default_tax_level,
        since_turn=turn,
    )


def _player_loses(m: _Month, plaza_id: int) -> CoreState:
    from plaza.sim.council import write_off_plaza
    from plaza.sim.supply import tidy_sites

    state = m.state
    terr = state.sub(Territory)
    for unit_id in terr.units_at(plaza_id):
        terr = terr.assign(unit_id, None)
    terr = terr.drop(plaza_id)
    if terr.home_plaza_id == plaza_id:
        held = terr.held_ids()
        if held:  # a player with none is landless: the home stays, unheld (question 14)
            terr = replace(terr, home_plaza_id=min(held))
    state = state.with_sub(terr)
    state, entries = write_off_plaza(state, m.data, plaza_id)
    m.entries.extend(entries)
    for entry in entries:
        for line in entry.lines:
            key = (entry.entity_id, line.account, line.currency or "USD")
            m.balances[key] = m.balances.get(key, 0) + line.amount
    return tidy_sites(state)


# --- ends (sub-task 20) ---------------------------------------------------------------------------


def _ends(
    m: _Month, war_id: int, totals_s: dict[str, float], offer_u: float, answer_u: float
) -> None:
    terms = m.data.balance.conflict
    war = _war(m, war_id)
    if not war.plazas:
        _end(m, war_id, TAKEN)
        return
    if war.attacker == PLAYER_ORG_ID and not any(working_members(m.state, p) for p in war.plazas):
        _end(m, war_id, WITHDRAWN)
        return
    for org in (war.attacker, war.defender):
        if org != PLAYER_ORG_ID and _collapses(m, org):
            _end(m, war_id, COLLAPSE)
            return
    if _agency_pressure(m.state, m.data, war):
        _end(m, war_id, AGENCY)
        return
    for side in (ATTACKER, DEFENDER):
        if _exhausted(m, war_id, side):
            _end(m, war_id, EXHAUSTION)
            return
    # a losing rival offers a truce
    whole = totals_s[ATTACKER] + totals_s[DEFENDER]
    for side in (ATTACKER, DEFENDER):
        org = war.attacker if side == ATTACKER else war.defender
        if org == PLAYER_ORG_ID or whole <= 0:
            continue
        losing = totals_s[side] * BP < terms.ai.losing_share_bp * whole
        if not losing or offer_u * BP >= terms.truce.rival_offer_bp:
            continue
        other = war.other(org)
        if other == PLAYER_ORG_ID:
            conflict = m.state.sub(Conflict)
            if not any(o.war_id == war_id for o in conflict.offers):
                offer = PendingTruce(war_id, m.state.turn)
                m.state = m.state.with_sub(replace(conflict, offers=(*conflict.offers, offer)))
                m.logs.append(log_item(m.state.turn, "war_truce_offered", war_id,
                                       rival=org_name(m.state, org)))  # fmt: skip
        elif answer_u * BP < truce_chance_bp(m.state, m.data, war, other):
            _end(m, war_id, TRUCE)
        return


def _exhausted(m: _Month, war_id: int, side: str) -> bool:
    terms = m.data.balance.conflict
    war = _war(m, war_id)
    org = war.attacker if side == ATTACKER else war.defender
    committed = sum(
        len(working_members(m.state, p)) if org == PLAYER_ORG_ID else 0 for p in war.plazas
    )
    if org != PLAYER_ORG_ID:
        rival = m.state.sub(Rivals).rival(org)
        committed = 0 if rival is None else round(rival_committed(terms, rival)) * len(war.plazas)
    cost = monthly_cost(terms, war, side, committed)
    cash_short = months_of_cash(dirty_cash(m.balances, org), cost) < terms.endurance.exhaust_months
    morale_low = _morale(m.state, org) < terms.endurance.exhaust_morale
    totals = war.totals(side)
    streak = totals.exhausted_months + 1 if (cash_short or morale_low) else 0
    _put(m, war.with_totals(side, replace(totals, exhausted_months=streak)))
    return streak >= terms.endurance.streak


def _morale(state: CoreState, org_id: int) -> float:
    if org_id != PLAYER_ORG_ID:
        rival = state.sub(Rivals).rival(org_id)
        return 50.0 if rival is None else rival.morale
    from plaza.sim.recruitment import Recruitment

    active = set(state.sub(Members).active_ids(PLAYER_ORG_ID))
    values = [
        ps.morale
        for ps in state.sub(Recruitment).person_states
        if ps.person_id in active and ps.morale is not None
    ]
    return sum(values) / len(values) if values else 50.0


def _collapses(m: _Month, org_id: int) -> bool:
    """A rival under `collapse_members`, or with no plaza and no cash, collapses: its holdings
    turn unaligned and its routes close."""
    terms = m.data.balance.conflict
    rivals = m.state.sub(Rivals)
    rival = rivals.rival(org_id)
    if rival is None or not rival.active:
        return True
    broke = not rival.held_ids() and dirty_cash(m.balances, org_id) <= 0
    if rival.members >= terms.endurance.collapse_members and not broke:
        return False
    rival = replace(rival, status=COLLAPSED, collapsed_turn=m.state.turn, holdings=(), routes=())
    m.state = m.state.with_sub(rivals.put(rival))
    m.state = news(m.state, m.data, org_id, "collapsed", 0, _cap(f"{rival.name} collapsed."))
    return True


def _agency_pressure(state: CoreState, data: GameData, war: War) -> bool:
    """A case of a kind in `stand_down_kinds` at `stand_down_stage` or later on either side, or
    attention "targeted" on both while both fight all-out."""
    terms = data.balance.conflict
    line = STAGES.index(terms.agency.stand_down_stage)
    enf = state.sub(Enforcement)
    for org in (war.attacker, war.defender):
        for pc in enf.open_cases():
            on_rival = pc.case.kind == "rival"
            if org == PLAYER_ORG_ID and on_rival:
                continue
            if org != PLAYER_ORG_ID and not (on_rival and pc.case.subject_id == org):
                continue
            if pc.case.kind in terms.agency.stand_down_kinds and pc.case.stage_index >= line:
                return True
    if not (war.attacker_intensity == war.defender_intensity == "all_out"):
        return False  # PL-M20: one side alone, the losing one, could end any war by escalating
    rows = {(r.kind, r.target_id): r.attention for r in target_rows(state)}

    def targeted(org: int) -> bool:
        key = ("organisation", org) if org == PLAYER_ORG_ID else ("rival", org)
        return rows.get(key, 0) >= TARGETED

    return targeted(war.attacker) and targeted(war.defender)


def _end(m: _Month, war_id: int, reason: str) -> None:
    m.state = end_war(m.state, m.data, war_id, reason)
    war = _war(m, war_id)
    m.logs.append(
        log_item(m.state.turn, "war_ended", war_id, reason=reason,
                 attacker=org_name(m.state, war.attacker),
                 defender=org_name(m.state, war.defender))
    )  # fmt: skip


def end_war(
    state: CoreState, data: GameData, war_id: int, reason: str, months: int | None = None
) -> CoreState:
    """End a war as it stands (holdings frozen); a truce also bars a new war for its months:
    `truce.months`, or the `months` a sit-down agreed (PL-M15)."""
    conflict = state.sub(Conflict)
    war = conflict.war(war_id)
    assert war is not None
    war = replace(war, status="ended", end_reason=reason, ended_turn=state.turn)
    conflict = conflict.put_war(war)
    if reason == TRUCE:
        lo, hi = min(war.attacker, war.defender), max(war.attacker, war.defender)
        until = state.turn + (data.balance.conflict.truce.months if months is None else months)
        truces = [t for t in conflict.truces if (t.a, t.b) != (lo, hi)]
        conflict = replace(
            conflict, truces=tuple(sorted((*truces, TruceRecord(lo, hi, until)),
                                          key=lambda t: (t.a, t.b)))
        )  # fmt: skip
    conflict = replace(conflict, offers=tuple(o for o in conflict.offers if o.war_id != war_id))
    state = state.with_sub(conflict)
    for org in (war.attacker, war.defender):
        if org != PLAYER_ORG_ID:
            line = _cap(
                f"The war between {org_name(state, war.attacker)} and "
                f"{org_name(state, war.defender)} ended ({reason})."
            )
            return news(state, data, org, "war", 0, line)
    return state


def truce_chance_bp(state: CoreState, data: GameData, war: War, org_id: int) -> int:
    """A rival's chance of accepting a truce (question 15): its personality's `truce_bp`, plus
    its losses, its short cash and its relation with the other side."""
    terms = data.balance.conflict.truce
    rival = state.sub(Rivals).rival(org_id)
    if rival is None:
        return BP
    side = war.side_of(org_id)
    assert side is not None
    totals = war.totals(side)
    base = data.rivals.personality(rival.personality).truce_bp
    losses = 0
    if totals.starting_members > 0:
        losses = terms.loss_weight_bp * 10 * totals.members_lost // totals.starting_members
    relation = terms.relation_weight_bp * rival.relation(war.other(org_id)) // 100
    return max(0, min(BP, base + losses + relation))


# --- the report (sub-task 23) ---------------------------------------------------------------------


def _report(m: _Month, war: War) -> LogItem:
    moved = sum(1 for f in war.fronts if not f.changed_hands and f.shift_bp != 0)
    held = sum(1 for f in war.fronts if not f.changed_hands and f.shift_bp == 0)
    changed = sum(1 for f in war.fronts if f.changed_hands)
    a, d = war.attacker_totals, war.defender_totals
    return log_item(
        m.state.turn, "war_report", war.id,
        attacker=org_name(m.state, war.attacker), defender=org_name(m.state, war.defender),
        moved=moved, held=held, changed=changed,
        attacker_lost=a.members_lost, defender_lost=d.members_lost,
        heat_bp=(a if war.attacker == PLAYER_ORG_ID else d).heat_bp,
        press_bp=(a if war.attacker == PLAYER_ORG_ID else d).press_bp,
    )  # fmt: skip


# --- opening a war (sub-task 16) ------------------------------------------------------------------


def open_war(
    state: CoreState, data: GameData, attacker: int, defender: int, plaza_id: int
) -> tuple[CoreState, War, LogItem]:
    """A new war over one plaza, or the plaza added to the war already between the two. The
    player's side opens at pressure; a rival's at its personality's intensity."""
    conflict = state.sub(Conflict)
    existing = conflict.at_war(attacker, defender)
    if existing is not None and existing.attacker == attacker:
        war = replace(existing, plazas=tuple(sorted({*existing.plazas, plaza_id})))
    else:
        war = War(
            id=conflict.next_war_id,
            attacker=attacker,
            defender=defender,
            plazas=(plaza_id,),
            opened_turn=state.turn,
            attacker_intensity=_opening_intensity(state, data, attacker),
            defender_intensity=_opening_intensity(state, data, defender),
            attacker_totals=SideTotals(starting_members=_org_members(state, attacker)),
            defender_totals=SideTotals(starting_members=_org_members(state, defender)),
        )
        conflict = replace(conflict, next_war_id=war.id + 1)
    state = state.with_sub(conflict.put_war(war))
    if PLAYER_ORG_ID in (attacker, defender):  # PL-M15: a toll agreed with an enemy is over
        sitdowns = state.sub(Sitdowns)
        dropped = sitdowns.drop_term(TOLL, war.other(PLAYER_ORG_ID))
        if dropped is not sitdowns:
            state = state.with_sub(dropped)
    item = log_item(
        state.turn, "war_opened", war.id, attacker=org_name(state, attacker),
        defender=org_name(state, defender), plaza=plaza_name(data, plaza_id),
    )  # fmt: skip
    for org in (attacker, defender):
        if org != PLAYER_ORG_ID:
            line = _cap(
                f"{org_name(state, attacker)} went to war with {org_name(state, defender)} "
                f"over {plaza_name(data, plaza_id)}."
            )
            state = news(state, data, org, "war", plaza_id, line)
            break
    return state, war, item


def _opening_intensity(state: CoreState, data: GameData, org_id: int) -> str:
    if org_id == PLAYER_ORG_ID:
        return INTENSITIES[0]
    rival = state.sub(Rivals).rival(org_id)
    return INTENSITIES[0] if rival is None else data.rivals.personality(rival.personality).intensity


def may_attack(state: CoreState, attacker: int, defender: int) -> str | None:
    """Why `attacker` may not open a war on `defender` now, or None."""
    conflict = state.sub(Conflict)
    if conflict.allied(attacker, defender) is not None:
        return "allied"
    if conflict.truce_between(attacker, defender, state.turn) is not None:
        return "truce"
    existing = conflict.at_war(attacker, defender)
    if existing is not None and existing.attacker != attacker:
        return "defending"
    return None


# --- alliances (sub-task 21) ----------------------------------------------------------------------


def shared_enemies(state: CoreState, a: int, b: int) -> int:
    """Organisations both `a` and `b` are at war with now."""
    conflict = state.sub(Conflict)

    def enemies(org: int) -> set[int]:
        return {w.other(org) for w in conflict.wars_of(org)}

    return len(enemies(a) & enemies(b))


def alliance_refusal(state: CoreState, data: GameData, proposer: int, other: int) -> str | None:
    """Why `other` refuses an alliance with `proposer`, or None if it agrees (question 16): its
    relation with the proposer, plus `shared_enemy_bonus` a shared enemy, against
    `accept_relation`; never while at war with it, or within `betrayal_years` of its betrayal."""
    terms = data.balance.conflict.alliance
    conflict = state.sub(Conflict)
    if proposer == other:
        return "self"
    if conflict.allied(proposer, other) is not None:
        return "allied"
    if conflict.at_war(proposer, other) is not None:
        return "at_war"
    since = state.turn - terms.betrayal_years * MONTHS_PER_YEAR
    if conflict.betrayed_since(other, proposer, since):
        return "betrayed"
    if other == PLAYER_ORG_ID:
        return None  # the player proposes only; a rival's offer to the player is not modelled
    rival = state.sub(Rivals).rival(other)
    if rival is None or not rival.active:
        return "gone"
    score = rival.relation(proposer) + terms.shared_enemy_bonus * shared_enemies(
        state, proposer, other
    )
    return None if score >= terms.accept_relation else "refused"


def form_alliance(
    state: CoreState, data: GameData, a: int, b: int
) -> tuple[CoreState, Alliance, LogItem]:
    conflict = state.sub(Conflict)
    alliance = Alliance(conflict.next_alliance_id, min(a, b), max(a, b), state.turn)
    conflict = replace(conflict.put_alliance(alliance), next_alliance_id=alliance.id + 1)
    state = state.with_sub(conflict)
    item = inbox_item(
        state.turn, PLAYER_ORG_ID, "alliance_formed", link_kind="alliance", link_id=alliance.id,
        a=org_name(state, alliance.a), b=org_name(state, alliance.b),
    )  # fmt: skip
    for org in (alliance.a, alliance.b):
        if org != PLAYER_ORG_ID:
            line = _cap(f"{org_name(state, alliance.a)} allied with {org_name(state, alliance.b)}.")
            state = news(state, data, org, "ally", 0, line)
            break
    return state, alliance, item


def break_alliance(
    state: CoreState, data: GameData, alliance_id: int, betrayer: int
) -> tuple[CoreState, LogItem]:
    """The alliance ends; the betrayed side's relation with the betrayer falls by
    `betrayal_relation` and it refuses to ally for `betrayal_years` (a `Betrayal`)."""
    terms = data.balance.conflict.alliance
    conflict = state.sub(Conflict)
    alliance = conflict.alliance(alliance_id)
    assert alliance is not None
    betrayed = alliance.partner(betrayer)
    conflict = replace(
        conflict.drop_alliance(alliance_id),
        betrayals=(*conflict.betrayals, Betrayal(betrayer, betrayed, state.turn)),
    )
    state = state.with_sub(conflict)
    rivals = state.sub(Rivals)
    rival = rivals.rival(betrayed)
    if rival is not None:
        rival = rival.with_relation(betrayer, rival.relation(betrayer) - terms.betrayal_relation)
        state = state.with_sub(rivals.put(rival))
    item = inbox_item(
        state.turn, PLAYER_ORG_ID, "alliance_broken", link_kind="alliance", link_id=alliance_id,
        betrayer=org_name(state, betrayer), betrayed=org_name(state, betrayed),
    )  # fmt: skip
    for org in (betrayer, betrayed):
        if org != PLAYER_ORG_ID:
            line = _cap(
                f"{org_name(state, betrayer)} broke its alliance with {org_name(state, betrayed)}."
            )
            state = news(state, data, org, "ally", 0, line)
            break
    return state, item
