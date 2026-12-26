"""The council (PL-M6; ADR PL-0007; PT ADR PT-0007; sim-core `simcore.governance`, SC-0007).

A held plaza is the leader's own or held by a **plaza holder**, a member of
`council.holder_min_rank` or above (Reece's decision 1). The leader holds at most
`leader_direct_max` plazas directly, the home plaza first; each further held plaza without a
holder loses `no_holder_penalty_bp` of control target (decision 2; read by
`plaza.sim.territory`). Holders sit on the council, at most `max_seats` of them (decision 4).

Each month, in the `council` phase (slot `checks`, after `territory` has posted the month's
plaza tax):

1. holders whose plaza is no longer held, or who left the organisation, lose it;
2. **tribute**: each holder keeps `earnings x (1 - rate)` of their plaza's posted tax
   (decision 3), posted in the dirty book (`D5450_holders_share`, or the player's purse
   `D1400_holder_purse` when the player is a holder); the rest, tribute, stays in cash;
3. **confidence**: `C <- C + drift x (T - C)` (PT-0007), with the target from earnings
   against expectation, tribute fairness, losses, relationship, an appointment bonus, heat (a
   hook, zero until PL-M5) and the Fixer's bonus. No draw;
4. **deposition**: months with weight-averaged confidence below the line are counted; at
   `low_months` a challenger rises, and a month later a removal motion is tallied: the leader
   survives (and the challenger may split away, one draw on the `council` alias), or is
   deposed and plays on as a holder (decision 10);
5. **the December council**: the agenda opens in November (a tribute motion and an expansion
   motion) and is voted in December on sim-core's `tally`, each ballot's noise from row 32
   `council_vote`, key (motion id, person id).

Every term shown is built from displayed values (posted money, the rule, counts, confidence
itself and the revealed range of loyalty), so Explain is exact and reveals nothing hidden
(SC-0008). Ambition, used only to break a tie between challengers, is never shown.
"""

from __future__ import annotations

import contextlib
import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Final, Protocol

from simcore.events.config import ColleaguesBalance
from simcore.governance import (
    CONFIDENCE_MAX,
    CONFIDENCE_MIN,
    CONFIDENCE_NEUTRAL,
    Body,
    Member,
    Motion,
    ballot_noise,
    remove_leader,
    succeed,
    tally,
)
from simcore.interfaces import KpiValue
from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.errors import SimError
from simcore.kernel.ledger import LedgerBalances, LedgerEntry, LedgerLine, account_balance
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.people.models import Person
from simcore.people.reveal import revealed_range
from simcore.state import CoreState

from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.books_state import Books
from plaza.sim.colleagues import label_midpoint, label_of
from plaza.sim.council_data import BP, CouncilBalance
from plaza.sim.council_state import (
    HOLDER,
    LEADER,
    NO_VOTE,
    Challenge,
    Council,
    CouncilMotion,
    HolderMonth,
    MotionKind,
    MotionSeat,
    PlazaHolder,
    Splinter,
    WorkPlaza,
)
from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.org_actions import DissolveUnit
from plaza.sim.org_actions import apply_action as apply_org_action
from plaza.sim.recruitment import commit, holder_of
from plaza.sim.sitdowns.effects import council_support
from plaza.sim.state import GAME_OVER, PLAYER_ORG_ID, Organisation
from plaza.sim.structure import active_units, org_view, player_person, tidy
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory

HOLDERS_SHARE: Final = "D5450_holders_share"
COUNCIL_PAYMENTS: Final = "D5460_council_payments"
HOLDER_PURSE: Final = "D1400_holder_purse"
DIRTY_LOSSES: Final = "D5500_losses"
DIRTY_SITES: Final = "D1200_sites"
CLEAN_LOSSES: Final = "C5500_losses"
CLEAN_FRONTS: Final = "C1100_fronts"
PLAZA_DIM: Final = "plaza"

VOTE_STREAM: Final = "council_vote"  # row 32, key (motion_id, person_id)
SPLIT_STREAM: Final = "council"  # PL-0009's alias of core row 17, key (challenge_id,)

# members a holder counts as lost (PL-M5c: an expulsion too, PL-M5b follow-up c)
LOSS_REASONS: Final = ("deserted", "arrested", "conflict", "expelled", "defected")
SPLIT_REASON: Final = "split"
NO_SUCCESSOR: Final = "no_successor"
PLAYER_CAPTURED: Final = "player_captured"  # PL-M5c: the player convicted as a deposed holder
FIXER: Final = "fixer"
LOYALTY: Final = "loyalty"
LEADERSHIP: Final = "leadership"
AMBITION: Final = "ambition"
TRAILING_MONTHS: Final = 12  # tunable-exempt: "the 12 trailing months" (the brief)
LOYALTY_MID: Final = 10.5  # tunable-exempt: the middle of the 1-20 attribute scale
LOYALTY_HALF: Final = 9.5  # tunable-exempt: half the 1-20 scale's width
POINTS_PER_RATE_STEP: Final = 1000  # tunable-exempt: 10 points of tribute rate, in bp
PERCENTILE_LOW: Final = 0.1  # tunable-exempt: the predicted range's low end (10th percentile)
PERCENTILE_HIGH: Final = 0.9  # tunable-exempt: its high end (90th percentile)

type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]


# --- small helpers --------------------------------------------------------------------------------


def unsigned_zero(value: float) -> float:
    """-0.0 as 0.0: equal, but encoded (and so digested) differently from the 0.0 a save
    reads back, so every stored term is normalised."""
    return value + 0.0


def clamp_confidence(value: float) -> float:
    return unsigned_zero(min(max(value, CONFIDENCE_MIN), CONFIDENCE_MAX))


def log_item(
    turn: int, template: str, link_kind: str | None, link_id: int | None, **params: int | str
) -> LogItem:
    ordered = tuple(sorted(params.items()))
    return LogItem(
        turn=turn,
        entity_id=PLAYER_ORG_ID,
        kind=template,
        message=", ".join(f"{k}={v}" for k, v in ordered),
        template=template,
        params=ordered,
        link_kind=link_kind,
        link_id=link_id,
    )


def entry(
    turn: int, memo: str, debit: str, credit: str, amount: int, plaza_key: str | None
) -> LedgerEntry:
    dims = () if plaza_key is None else ((PLAZA_DIM, plaza_key),)
    return LedgerEntry(
        turn,
        PLAYER_ORG_ID,
        memo,
        (LedgerLine(debit, amount, dims=dims), LedgerLine(credit, -amount, dims=dims)),
        book=DIRTY,
    )


def name_of(state: CoreState, person_id: int) -> str:
    person = state.sub(Members).person(person_id)
    return "" if person is None else f"{person.first_name} {person.last_name}".strip()


def plaza_key(data: GameData, plaza_id: int) -> str | None:
    return next((p.key for p in data.plazas.plazas if p.id == plaza_id), None)


def plaza_name(data: GameData, plaza_id: int) -> str:
    return next((p.name for p in data.world.plazas if p.id == plaza_id), str(plaza_id))


def year_of(state: CoreState, turn: int | None = None) -> int:
    return turn_to_ym(state.turn if turn is None else turn, state.meta.start_ym)[0]


def month_of(state: CoreState) -> int:
    return turn_to_ym(state.turn, state.meta.start_ym)[1]


def leader_id_of(council: Council, player: int) -> int:
    """The council's leader: the player (`player`, the player's person) unless a challenger
    deposed them. PL-M5c: never the founding leader's id after a capture and succession."""
    return council.leader_id or player


def council_leader(state: CoreState) -> int:
    """The council's leader in `state` (`leader_id_of` with the player's person)."""
    return leader_id_of(state.sub(Council), player_person(state))


def is_player_holder(council: Council, holder: PlazaHolder, player: int) -> bool:
    """The player plays on as this holder (holder standing, after a deposition)."""
    return council.standing == HOLDER and holder.person_id == player


def active_member_ids(state: CoreState) -> set[int]:
    return set(state.sub(Members).active_ids(PLAYER_ORG_ID))


def rank_at_least(data: GameData, rank: str, minimum: str) -> bool:
    keys = data.roles.rank_keys()
    return rank in keys and keys.index(rank) >= keys.index(minimum)


def revealed_mid(state: CoreState, person: Person, key: str) -> tuple[int, int]:
    """The organisation's revealed range of an attribute (the numbers the screens show)."""
    reveal = state.sub(Members).reveal(PLAYER_ORG_ID, person.id)
    if reveal is None:
        return (1, 20)  # tunable-exempt: an unknown attribute spans the whole 1-20 scale
    return revealed_range(person, reveal, key)


# --- New game and old saves -----------------------------------------------------------------------


def start_council(state: CoreState, data: GameData) -> Council:
    """The council at New game: the starting rule and mandate, no holders."""
    cb = data.balance.council
    return Council(
        started=True,
        rate_bp=cb.tribute.start_rate_bp,
        rate_set_turn=state.turn,
        mandate=cb.expansion.start_mandate,
        mandate_year=year_of(state),
        claims_year=year_of(state),
        leader_id=player_person(state),
    )


def ensure_council(state: CoreState, data: GameData) -> CoreState:
    """A save brought forward by 0008 starts its council at the first council phase."""
    if state.sub(Council).started:
        return state
    return state.with_sub(start_council(state, data))


# --- the leader's own plazas (Reece's decision 2) -------------------------------------------------


def penalised_plazas(state: CoreState, data: GameData) -> frozenset[int]:
    """Held plazas with no holder beyond the `leader_direct_max` the leader holds directly
    (the home plaza first, then by id): each loses `no_holder_penalty_bp` of control target."""
    terr = state.sub(Territory)
    council = state.sub(Council)
    free = [h.plaza_id for h in terr.holds if h.held and council.holder_at(h.plaza_id) is None]
    free.sort(key=lambda p: (p != terr.home_plaza_id, p))
    return frozenset(free[data.balance.council.leader_direct_max :])


def no_holder_penalty_bp(state: CoreState, data: GameData, plaza_id: int) -> int:
    if plaza_id in penalised_plazas(state, data):
        return data.balance.council.no_holder_penalty_bp
    return 0


# --- seats and weights ----------------------------------------------------------------------------


def trailing(council: Council, person_id: int, turn: int) -> tuple[HolderMonth, ...]:
    """A holder's months within the 12 before `turn` (inclusive of `turn - 1`) and `turn`."""
    return tuple(m for m in council.months_of(person_id) if turn - TRAILING_MONTHS < m.turn <= turn)


def earnings_12(council: Council, person_id: int, turn: int) -> int:
    return sum(m.earnings_cents for m in trailing(council, person_id, turn))


def live_weight(council: Council, person_id: int, turn: int, cb: CouncilBalance) -> int:
    """A seat's weight: 12 trailing months' plaza earnings in `weight_unit_cents`, at least
    `min_weight` (Reece's decision 5)."""
    return max(
        cb.vote.min_weight, earnings_12(council, person_id, turn) // cb.vote.weight_unit_cents
    )


def reseat(council: Council, turn: int, cb: CouncilBalance, *, full: bool) -> Council:
    """Fill free seats with unseated holders by 12 months' earnings (ties: the earlier
    appointment, then the lower person id); with `full`, every seat is re-ranked."""

    def rank(h: PlazaHolder) -> tuple[int, int, int]:
        return (-earnings_12(council, h.person_id, turn), h.since_turn, h.person_id)

    ordered = sorted(council.holders, key=rank)
    if full:
        chosen = {h.person_id for h in ordered[: cb.max_seats]}
    else:
        chosen = {h.person_id for h in council.holders if h.seated}
        for h in ordered:
            if len(chosen) >= cb.max_seats:
                break
            chosen.add(h.person_id)
    for h in council.holders:
        if h.seated != (h.person_id in chosen):
            council = council.put_holder(replace(h, seated=h.person_id in chosen))
    return council


def council_body(council: Council, turn: int, cb: CouncilBalance, player: int) -> Body:
    """sim-core's `Body` over the seated holders the leader's confidence is counted on (the
    player as a holder is seated but holds no confidence in the new leader, so is left out),
    with each seat's live weight."""
    members = tuple(
        Member(h.person_id, live_weight(council, h.person_id, turn, cb), h.confidence)
        for h in council.seated()
        if not is_player_holder(council, h, player)
    )
    return Body(id=1, key="council", members=members, leader_id=leader_id_of(council, player))


def mean_confidence(council: Council, turn: int, cb: CouncilBalance, player: int) -> float | None:
    body = council_body(council, turn, cb, player)
    return body.mean_confidence() if body.members else None


# --- holders who lose their plaza -----------------------------------------------------------------


def reconcile(state: CoreState, data: GameData) -> tuple[CoreState, tuple[LogItem, ...]]:
    """Drop holders whose plaza is no longer held or who left the organisation, and fill
    free seats. Called after every action and at the start of the council phase."""
    council = state.sub(Council)
    terr = state.sub(Territory)
    active = active_member_ids(state)
    logs: list[LogItem] = []
    for h in council.holders:
        hold = terr.hold(h.plaza_id)
        if hold is not None and hold.held and h.person_id in active:
            continue
        council = council.drop_holder(h.plaza_id)
        logs.append(
            log_item(
                state.turn,
                "holder_lost_plaza",
                "plaza",
                h.plaza_id,
                name=name_of(state, h.person_id),
                plaza=plaza_name(data, h.plaza_id),
            )
        )
    if not logs:
        return state, ()
    return state.with_sub(reseat(council, state.turn, data.balance.council, full=False)), tuple(
        logs
    )


# --- tribute (Reece's decision 3) -----------------------------------------------------------------


def split_earnings(earnings: int, rate_bp: int) -> tuple[int, int]:
    """(share, tribute): the holder keeps `earnings x (1 - rate)`, rounded down; the rest is
    tribute, so the two always add to the earnings exactly."""
    share = earnings * (BP - rate_bp) // BP
    return share, earnings - share


def expected_share_cents(data: GameData, plaza_id: int) -> int:
    """A holder's expected monthly share (Reece's decision 6): their plaza's tax at standard,
    full control, not contested, at the starting rate."""
    from plaza.sim.territory import plaza_by_id, tax_base_cents

    plaza = plaza_by_id(data, plaza_id)
    if plaza is None:
        return 0
    base = tax_base_cents(data.balance.territory, plaza)
    return split_earnings(base, data.balance.council.tribute.start_rate_bp)[0]


# --- confidence -----------------------------------------------------------------------------------


class CouncilHeat(Protocol):
    """Organisation heat's term in a holder's confidence target (ADR PL-0007 section 1): a
    hook PL-M5 fills; it returns points (negative lowers confidence)."""

    def points(self, state: CoreState, data: GameData, holder: PlazaHolder) -> float: ...


class NoHeat:
    """Heat's term before PL-M5: zero."""

    def points(self, state: CoreState, data: GameData, holder: PlazaHolder) -> float:
        return 0.0


NO_HEAT: Final = NoHeat()


def custody_influence(state: CoreState, data: GameData) -> float:
    """The share the leader's lobbying and sit-downs count for (PL-M5b sub-task 10): 1 at
    liberty; `custody.influence_bp` in custody, `extradition_influence_bp` in the extradition
    era. From PL-M10c the same share scales the leader's own work (`plaza.sim.custody`)."""
    from plaza.sim.custody import custody_share

    return custody_share(state, data)


@dataclass(frozen=True, slots=True)
class ConfidenceTerms:
    earnings: float
    fairness: float
    losses: float
    relationship: float
    appointed: float
    heat: float
    background: float

    @property
    def target(self) -> float:
        return clamp_confidence(
            CONFIDENCE_NEUTRAL
            + self.earnings
            + self.fairness
            + self.losses
            + self.relationship
            + self.appointed
            + self.heat
            + self.background
        )


def earnings_term(share: int, expected: int, span: float) -> float:
    if expected <= 0:
        return 0.0
    return unsigned_zero(span * max(-1.0, min(1.0, (share - expected) / expected)))


def fairness_term(rate_bp: int, cb: CouncilBalance) -> float:
    t = cb.tribute
    return unsigned_zero(
        cb.confidence.fairness_span * (t.start_rate_bp - rate_bp) / (t.max_rate_bp - t.min_rate_bp)
    )


def losses_term(lost: int, owed: int, cb: CouncilBalance) -> float:
    c = cb.confidence
    return unsigned_zero(-min(c.losses_span, c.loss_per_member * lost + c.owed_per_member * owed))


def relationship_term(lo: int, hi: int, cb: CouncilBalance) -> float:
    """PL-M6's term, from the holder's revealed loyalty (before PL-M10c; kept for its tests)."""
    mid = (lo + hi) / 2
    return unsigned_zero(cb.confidence.relationship_span * (mid - LOYALTY_MID) / LOYALTY_HALF)


def relationship_label_term(label: str, cb: CouncilBalance, cfg: ColleaguesBalance) -> float:
    """PL-M10c (PL-M8 question 9): the holder's relationship with the leader, read from the
    pair's label at its band's midpoint, on the same span (`relationship_span` at the top of
    the range, minus it at the bottom)."""
    mid = label_midpoint(label, cfg)
    return unsigned_zero(cb.confidence.relationship_span * mid / cfg.range.hi)


def appointed_term(since_turn: int, turn: int, cb: CouncilBalance) -> float:
    c = cb.confidence
    left = c.appointed_months - (turn - since_turn)
    return unsigned_zero(c.appointed_bonus * max(0, left) / c.appointed_months)


def step(before: float, target: float, cb: CouncilBalance) -> float:
    return clamp_confidence(before + cb.confidence.drift_bp / BP * (target - before))


# --- the month ------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CouncilMonth:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def _work_map(state: CoreState) -> dict[int, int]:
    from plaza.sim.territory import plaza_of_members

    return plaza_of_members(state.sub(Territory), org_view(state))


def _losses_this_month(state: CoreState) -> dict[int, int]:
    """Members lost this month (desertion, arrest, conflict) by the plaza they worked at the
    last council phase."""
    council = state.sub(Council)
    where = {w.person_id: w.plaza_id for w in council.work}
    out: dict[int, int] = {}
    for e in state.sub(Members).employments:
        if e.entity_id != PLAYER_ORG_ID or e.status != "ended" or e.end_turn != state.turn:
            continue
        if e.end_reason in LOSS_REASONS and e.person_id in where:
            plaza = where[e.person_id]
            out[plaza] = out.get(plaza, 0) + 1
    return out


def tribute_and_confidence(
    state: CoreState, data: GameData, heat: CouncilHeat
) -> tuple[CoreState, tuple[LedgerEntry, ...]]:
    """Steps 2 and 3: each holder's tribute, month record and confidence step, in plaza order."""
    cb = data.balance.council
    council = state.sub(Council)
    terr = state.sub(Territory)
    members = state.sub(Members)
    books = state.sub(Books)
    turn = state.turn
    lost_now = _losses_this_month(state)
    where = _work_map(state)
    me = player_person(state)
    fixer = state.sub(Organisation).background == FIXER and council.standing == LEADER
    entries: list[LedgerEntry] = []
    months = [m for m in council.months if m.turn > turn - TRAILING_MONTHS]
    for h in council.holders:
        hold = terr.hold(h.plaza_id)
        earnings = hold.yield_cents if hold is not None and hold.held else 0
        share, tribute = split_earnings(earnings, council.rate_bp)
        player = is_player_holder(council, h, me)
        if share > 0:
            debit = HOLDER_PURSE if player else HOLDERS_SHARE
            memo = "Holder's purse" if player else "Holders' share"
            entries.append(entry(turn, memo, debit, DIRTY_CASH, share, plaza_key(data, h.plaza_id)))
            if player:
                council = replace(council, purse_cents=council.purse_cents + share)
        months.append(
            HolderMonth(h.person_id, turn, h.plaza_id, earnings, share, lost_now.get(h.plaza_id, 0))
        )
        new = replace(
            h,
            earnings_cents=earnings,
            share_cents=share,
            tribute_cents=tribute,
            rate_bp=council.rate_bp,
        )
        person = members.person(h.person_id)
        if not player and person is not None:
            mine = [m for m in months if m.person_id == h.person_id]
            share_12 = sum(m.share_cents for m in mine)
            expected_12 = expected_share_cents(data, h.plaza_id) * len(mine)
            lost_12 = sum(m.lost for m in mine)
            owed = sum(
                1
                for pid, plaza in where.items()
                if plaza == h.plaza_id and pid != h.person_id and books.owed_to(pid) is not None
            ) + (1 if books.owed_to(h.person_id) is not None else 0)
            lo, hi = revealed_mid(state, person, LOYALTY)
            pair_label = label_of(state, data.balance.events.colleagues, h.person_id, me)
            terms = ConfidenceTerms(
                earnings=earnings_term(share_12, expected_12, cb.confidence.earnings_span),
                fairness=fairness_term(council.rate_bp, cb),
                losses=losses_term(lost_12, owed, cb),
                relationship=relationship_label_term(
                    pair_label, cb, data.balance.events.colleagues
                ),
                appointed=appointed_term(h.since_turn, turn, cb),
                heat=unsigned_zero(heat.points(state, data, h)),
                background=cb.confidence.fixer_bonus if fixer else 0.0,
            )
            after = step(h.confidence, terms.target, cb)
            new = replace(
                new,
                confidence=after,
                last_turn=turn,
                last_before=h.confidence,
                last_target=terms.target,
                last_after=after,
                t_earnings=terms.earnings,
                t_fairness=terms.fairness,
                t_losses=terms.losses,
                t_relationship=terms.relationship,
                t_appointed=terms.appointed,
                t_heat=terms.heat,
                t_background=terms.background,
                share_12_cents=share_12,
                expected_12_cents=expected_12,
                months_counted=len(mine),
                lost_12=lost_12,
                owed=owed,
                loyalty_lo=lo,
                loyalty_hi=hi,
                relationship_label=pair_label,
            )
        else:
            new = replace(new, last_turn=turn)
        council = council.put_holder(new)
    months.sort(key=lambda m: (m.person_id, m.turn))
    work = tuple(WorkPlaza(pid, plaza) for pid, plaza in sorted(where.items()))
    council = replace(council, months=tuple(months), work=work)
    return state.with_sub(council), tuple(entries)


def council_month(
    state: CoreState, rng: RngFactory, data: GameData, heat: CouncilHeat = NO_HEAT
) -> CouncilMonth:
    """The council phase's body (the module docstring's steps, in order)."""
    if state.sub(Council).game_over:
        return CouncilMonth(state, (), ())
    state = ensure_council(state, data)
    state, logs = reconcile(state, data)
    state, entries = tribute_and_confidence(state, data, heat)
    out_logs: list[LogItem] = [*logs]
    out_entries: list[LedgerEntry] = [*entries]
    state, more_e, more_l = deposition(state, rng, data)
    out_entries += more_e
    out_logs += more_l
    state, more_e, more_l = meeting(state, rng, data)
    out_entries += more_e
    out_logs += more_l
    state, more_l = alliance_breaks(state, rng, data)  # PL-M7b
    out_logs += more_l
    return CouncilMonth(state, tuple(out_entries), tuple(out_logs))


def alliance_breaks(
    state: CoreState, rng: RngFactory, data: GameData
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """PL-M7b (question 16): each open `break_alliance` motion is voted in the council phase
    after it was proposed; passed, the alliance breaks with the player as the betrayer."""
    from plaza.sim.conflict import break_alliance
    from plaza.sim.conflict_state import Conflict

    logs: list[LogItem] = []
    for m in state.sub(Council).open_motions():
        if m.kind != "break_alliance":
            continue
        state, done = resolve(state, rng, data, m.id)
        logs += _minutes(state, data, done)
        alliance = state.sub(Conflict).alliance(done.subject_id)
        if done.status == "passed" and alliance is not None:
            state, item = break_alliance(state, data, alliance.id, PLAYER_ORG_ID)
            logs.append(item)
    return state, tuple(logs)


# --- motions and the predicted range --------------------------------------------------------------


def expansion_sign(state: CoreState, cb: CouncilBalance) -> float:
    """+1 while holders hold fewer than `crowding` plazas each on average; -1 above."""
    held = len(state.sub(Territory).held_ids())
    holders = max(1, len(state.sub(Council).holders))
    return 1.0 if held / holders < cb.vote.crowding else -1.0


@dataclass(frozen=True, slots=True)
class UtilityTerms:
    """One seat's ballot on one motion, before noise: every term from shown values."""

    person_id: int
    weight: int
    confidence: float
    support: float  # from confidence: + keeps the leader / backs the leader's proposal
    proposal: float  # what the proposal does to them
    lobby: float
    fixed: int  # NO_VOTE, 0 or 1

    @property
    def utility(self) -> float:
        return self.support + self.proposal + self.lobby


def utility_terms(
    state: CoreState, data: GameData, motion: CouncilMotion, seat: MotionSeat
) -> UtilityTerms:
    cb = data.balance.council
    council = state.sub(Council)
    holder = council.holder(seat.person_id)
    confidence = CONFIDENCE_NEUTRAL if holder is None else holder.confidence
    support = cb.vote.confidence_weight * (confidence - CONFIDENCE_NEUTRAL) / CONFIDENCE_NEUTRAL
    lobby = (cb.lobby.payment_utility if seat.paid else 0.0) + (
        cb.lobby.sitdown_utility if seat.sitdown else 0.0
    )
    lobby += council_support(state, motion.id, seat.person_id)  # PL-M15: a sit-down's step
    influence = custody_influence(state, data)  # PL-M5b: the leader lobbies from custody
    if influence != 1.0:
        lobby *= influence
    proposal = 0.0
    if motion.kind == "tribute":
        proposal = (
            cb.vote.tribute_weight * (motion.standing - motion.proposal) / POINTS_PER_RATE_STEP
        )
    elif motion.kind == "expansion":
        proposal = cb.vote.expansion_term * motion.proposal * expansion_sign(state, cb)
    fixed = seat.fixed
    if (
        fixed == NO_VOTE
        and holder is not None
        and is_player_holder(council, holder, player_person(state))
    ):
        fixed = 1 if motion.kind != "remove_leader" else 0  # the player as a holder: decision 10
    if motion.kind == "remove_leader":  # yes removes the leader: the signs turn over
        support, lobby = -support, -lobby
    return UtilityTerms(seat.person_id, seat.weight, confidence, support, proposal, lobby, fixed)


def yes_chance(u: UtilityTerms, sd: float) -> float:
    if u.fixed != NO_VOTE:
        return float(u.fixed)
    return 0.5 * (1.0 + math.erf(u.utility / (sd * math.sqrt(2.0))))


@dataclass(frozen=True, slots=True)
class Prediction:
    low_bp: int  # the yes share's 10th percentile, of the weight cast
    high_bp: int  # its 90th percentile
    pass_bp: int  # the chance the motion passes
    terms: tuple[UtilityTerms, ...]
    chances_bp: tuple[int, ...]  # each seat's yes chance


def predict(state: CoreState, data: GameData, motion_id: int) -> Prediction:
    """The exact distribution of the yes weight over the seats (at most 2**9 outcomes, by
    dynamic programming over integer weights), from each seat's yes chance at the utility the
    player can see. Pure; draws nothing."""
    council = state.sub(Council)
    motion = council.motion(motion_id)
    assert motion is not None
    sd = data.balance.council.vote.sd
    terms = tuple(utility_terms(state, data, motion, s) for s in council.seats_of(motion_id))
    chances = tuple(yes_chance(t, sd) for t in terms)
    dist: dict[int, float] = {0: 1.0}
    for t, p in zip(terms, chances, strict=True):
        nxt: dict[int, float] = {}
        for yes, prob in dist.items():
            nxt[yes + t.weight] = nxt.get(yes + t.weight, 0.0) + prob * p
            nxt[yes] = nxt.get(yes, 0.0) + prob * (1.0 - p)
        dist = nxt
    total = sum(t.weight for t in terms)
    if total == 0:
        return Prediction(0, 0, 0, terms, tuple(round(p * BP) for p in chances))
    passing = sum(prob for yes, prob in dist.items() if yes * BP >= motion.threshold_bp * total)
    acc, low, high = 0.0, None, None
    for yes in sorted(dist):
        acc += dist[yes]
        if low is None and acc >= PERCENTILE_LOW - 1e-12:
            low = yes
        if high is None and acc >= PERCENTILE_HIGH - 1e-12:
            high = yes
    assert low is not None and high is not None
    return Prediction(
        low * BP // total,
        high * BP // total,
        round(passing * BP),
        terms,
        tuple(round(p * BP) for p in chances),
    )


def open_motion(
    council: Council,
    turn: int,
    kind: MotionKind,
    proposal: int,
    standing: int,
    threshold_bp: int,
    cb: CouncilBalance,
    subject_id: int = 0,
) -> tuple[Council, CouncilMotion]:
    motion = CouncilMotion(
        id=council.next_motion_id,
        kind=kind,
        opened_turn=turn,
        proposal=proposal,
        standing=standing,
        threshold_bp=threshold_bp,
        subject_id=subject_id,
    )
    council = replace(council.put_motion(motion), next_motion_id=motion.id + 1)
    for h in council.seated():
        fixed = 1 if (kind == "remove_leader" and h.person_id == subject_id) else NO_VOTE
        council = council.put_seat(MotionSeat(motion.id, h.person_id, h.weight, fixed=fixed))
    return council, motion


def resolve(
    state: CoreState, rng: RngFactory, data: GameData, motion_id: int
) -> tuple[CoreState, CouncilMotion]:
    """Tally a motion on sim-core's `tally`: each seat's utility as `utility_terms`, noise from
    row 32 keyed (motion id, person id), fixed votes as given."""
    cb = data.balance.council
    council = state.sub(Council)
    cm = council.motion(motion_id)
    assert cm is not None
    seats = council.seats_of(motion_id)
    terms = {s.person_id: utility_terms(state, data, cm, s) for s in seats}
    body = Body(
        id=1,
        key="council",
        members=tuple(Member(s.person_id, s.weight, terms[s.person_id].confidence) for s in seats),
        leader_id=leader_id_of(council, player_person(state)),
    )
    motion = Motion(cm.id, 1, cm.kind, cm.subject_id or None, cm.threshold_bp, cm.opened_turn)
    noises = {
        s.person_id: ballot_noise(rng, state.turn, VOTE_STREAM, cm.id, s.person_id, cb.vote.sd)
        for s in seats
    }
    fixed = {pid: t.fixed == 1 for pid, t in terms.items() if t.fixed != NO_VOTE}
    done = tally(
        body, motion, lambda m: terms[m.person_id].utility, noises.__getitem__, fixed=fixed
    )
    votes = dict(done.ballots)
    for s in seats:
        council = council.put_seat(
            replace(s, vote=1 if votes[s.person_id] else 0, noise=noises[s.person_id])
        )
    resolved = replace(
        cm,
        status=done.status,
        yes_weight=int(done.yes_weight),
        no_weight=int(done.no_weight),
        resolved_turn=state.turn,
    )
    council = council.put_motion(resolved)
    return state.with_sub(council), resolved


def _minutes(state: CoreState, data: GameData, m: CouncilMotion) -> list[LogItem]:
    council = state.sub(Council)
    logs = [
        log_item(
            state.turn,
            f"council_{m.kind}_{m.status}",
            "motion",
            m.id,
            proposal=m.proposal,
            yes=m.yes_weight,
            no=m.no_weight,
        )
    ]
    for s in council.seats_of(m.id):
        logs.append(
            log_item(
                state.turn,
                "council_ballot",
                "person",
                s.person_id,
                name=name_of(state, s.person_id),
                vote="yes" if s.vote == 1 else "no",
                weight=s.weight,
            )
        )
    return logs


# --- the December council (ADR PL-0007 section 3) -------------------------------------------------


def meeting(state: CoreState, rng: RngFactory, data: GameData) -> Outcome:
    """November: the agenda opens (seats re-ranked, weights fixed, a tribute and an expansion
    motion proposing the standing values). December: the open agenda is tallied and applied."""
    cb = data.balance.council
    council = state.sub(Council)
    month = month_of(state)
    agenda = [m for m in council.open_motions() if m.kind in ("tribute", "expansion")]
    if month == cb.meeting_month and agenda:
        logs: list[LogItem] = []
        for m in agenda:
            state, done = resolve(state, rng, data, m.id)
            council = state.sub(Council)
            if done.kind == "tribute" and done.status == "passed":
                council = replace(council, rate_bp=done.proposal, rate_set_turn=state.turn)
            if done.kind == "expansion":
                mandate = done.proposal if done.status == "passed" else 0
                council = replace(council, mandate=mandate, mandate_year=year_of(state) + 1)
            state = state.with_sub(council)
            logs += _minutes(state, data, done)
        return state, (), tuple(logs)
    if month != cb.agenda_month or agenda:
        return state, (), ()
    council = reseat(council, state.turn, cb, full=True)
    council = replace(
        council,
        holders=tuple(
            replace(h, weight=live_weight(council, h.person_id, state.turn, cb))
            for h in council.holders
        ),
        sitdowns_used=0,
    )
    if len(council.seated()) < cb.min_members:
        return state.with_sub(council), (), ()
    npc = council.standing == HOLDER
    council, tm = open_motion(
        council, state.turn, "tribute", council.rate_bp, council.rate_bp,
        cb.vote.tribute_threshold_bp, cb,
    )  # fmt: skip
    council, _expansion = open_motion(
        council, state.turn, "expansion", 0 if npc else council.mandate, 0,
        cb.vote.expansion_threshold_bp, cb,
    )  # fmt: skip
    item = log_item(state.turn, "council_agenda", "motion", tm.id, seats=len(council.seated()))
    return state.with_sub(council), (), (item,)


# --- deposition (ADR PL-0007 section 4) -----------------------------------------------------------


def choose_challenger(state: CoreState, council: Council) -> PlazaHolder | None:
    """In leader standing: the seated holder with the lowest confidence, ties to higher
    ambition (true value, used only here and never shown) then the lower person id. In holder
    standing the player, when seated, stands (decision 10)."""
    seated = council.seated()
    player = player_person(state)
    if council.standing == HOLDER:
        mine = next((h for h in seated if h.person_id == player), None)
        if mine is not None:
            return mine
    candidates = [h for h in seated if not is_player_holder(council, h, player)]
    if not candidates:
        return None
    members = state.sub(Members)

    def ambition(h: PlazaHolder) -> float:
        p = members.person(h.person_id)
        return 0.0 if p is None else float(p.personality[AMBITION])

    return min(candidates, key=lambda h: (h.confidence, -ambition(h), h.person_id))


def deposition(state: CoreState, rng: RngFactory, data: GameData) -> Outcome:
    cb = data.balance.council
    council = state.sub(Council)
    challenge = council.open_challenge()
    if challenge is not None:
        return resolve_challenge(state, rng, data, challenge)
    mean = mean_confidence(council, state.turn, cb, player_person(state))
    low = mean is not None and mean < cb.confidence.low
    months_low = council.months_low + 1 if low else 0
    council = replace(council, months_low=months_low)
    if months_low < cb.confidence.low_months:
        return state.with_sub(council), (), ()
    challenger = choose_challenger(state, council)
    if challenger is None:
        return state.with_sub(council), (), ()
    council = replace(council, months_low=0, sitdowns_used=0)
    council = council.put_holder(
        replace(challenger, weight=live_weight(council, challenger.person_id, state.turn, cb))
    )
    council = replace(
        council,
        holders=tuple(
            replace(h, weight=live_weight(council, h.person_id, state.turn, cb)) if h.seated else h
            for h in council.holders
        ),
    )
    council, motion = open_motion(
        council, state.turn, "remove_leader", 0, 0, cb.vote.remove_threshold_bp, cb,
        subject_id=challenger.person_id,
    )  # fmt: skip
    ch = Challenge(
        id=council.next_challenge_id,
        challenger_id=challenger.person_id,
        plaza_id=challenger.plaza_id,
        opened_turn=state.turn,
        motion_id=motion.id,
    )
    council = replace(council.put_challenge(ch), next_challenge_id=ch.id + 1)
    item = log_item(
        state.turn,
        "challenger_rises",
        "person",
        challenger.person_id,
        name=name_of(state, challenger.person_id),
        plaza=plaza_name(data, challenger.plaza_id),
    )
    return state.with_sub(council), (), (item,)


def split_chance_bp(confidence: float, cb: CouncilBalance) -> int:
    low = cb.confidence.low
    if low <= 0:
        return 0
    return round(cb.deposition.split_bp * max(0.0, low - confidence) / low)


def resolve_challenge(state: CoreState, rng: RngFactory, data: GameData, ch: Challenge) -> Outcome:
    cb = data.balance.council
    council = state.sub(Council)
    challenger = council.holder(ch.challenger_id)
    motion = council.motion(ch.motion_id)
    if challenger is None or motion is None or motion.status != "open":
        # the challenger left or lost their plaza: the challenge lapses as survived
        council = council.put_challenge(replace(ch, status="survived", resolved_turn=state.turn))
        if motion is not None and motion.status == "open":
            council = council.put_motion(replace(motion, status="failed", resolved_turn=state.turn))
        return state.with_sub(council), (), (log_item(state.turn, "challenge_lapsed", None, None),)
    state, done = resolve(state, rng, data, motion.id)
    logs = _minutes(state, data, done)
    if done.status == "passed":
        state, entries, more = depose(state, data, ch)
        return state, entries, (*logs, *more)
    council = state.sub(Council)
    if council.standing == HOLDER and ch.challenger_id == player_person(state):
        council = council.put_challenge(replace(ch, status="survived", resolved_turn=state.turn))
        item = log_item(state.turn, "challenge_failed_player", None, None)
        return state.with_sub(council), (), (*logs, item)
    chance = split_chance_bp(challenger.confidence, cb)
    draw = float(rng.stream(state.turn, "council", ch.id).random())  # SPLIT_STREAM
    if draw * BP < chance:
        council = council.put_challenge(
            replace(ch, status="split", resolved_turn=state.turn, split_chance_bp=chance)
        )
        state, entries, more = split_away(state.with_sub(council), data, ch)
        return state, entries, (*logs, *more)
    shocked = clamp_confidence(challenger.confidence - cb.deposition.failed_challenge_shock)
    council = council.put_holder(replace(challenger, confidence=shocked))
    council = council.put_challenge(
        replace(ch, status="survived", resolved_turn=state.turn, split_chance_bp=chance)
    )
    item = log_item(
        state.turn,
        "leader_survived",
        "person",
        ch.challenger_id,
        name=name_of(state, ch.challenger_id),
    )
    return state.with_sub(council), (), (*logs, item)


def _reset_confidence(council: Council, value: float) -> Council:
    return replace(council, holders=tuple(replace(h, confidence=value) for h in council.holders))


def depose(state: CoreState, data: GameData, ch: Challenge) -> Outcome:
    """A passed removal (decision 10). The challenger leads: sim-core's `remove_leader` then
    `succeed` with the challenger alone eligible; every confidence resets to neutral (sim-core's
    succession). When the challenger is the player, they lead again: their purse joins cash."""
    cb = data.balance.council
    council = state.sub(Council)
    player = player_person(state)
    body = council_body(council, state.turn, cb, player)
    if all(m.person_id != ch.challenger_id for m in body.members):
        body = Body(
            id=1,
            key="council",
            members=tuple(
                sorted((*body.members, Member(ch.challenger_id, 1)), key=lambda m: m.person_id)
            ),
            leader_id=body.leader_id,
        )
    motion = Motion(
        ch.motion_id,
        1,
        "remove_leader",
        ch.challenger_id,
        cb.vote.remove_threshold_bp,
        ch.opened_turn,
        status="passed",
    )
    body = succeed(
        remove_leader(body, motion, state.turn),
        state.turn,
        lambda _p: 0.0,
        eligible=(ch.challenger_id,),
    )
    assert body.leader_id == ch.challenger_id
    entries: list[LedgerEntry] = []
    council = council.put_challenge(replace(ch, status="deposed", resolved_turn=state.turn))
    council = council.drop_holder(ch.plaza_id)
    council = _reset_confidence(council, CONFIDENCE_NEUTRAL)
    if ch.challenger_id == player:
        if council.purse_cents > 0:
            entries.append(
                entry(
                    state.turn,
                    "Purse returned",
                    DIRTY_CASH,
                    HOLDER_PURSE,
                    council.purse_cents,
                    None,
                )
            )
        council = replace(council, standing=LEADER, leader_id=player, purse_cents=0)
        item = log_item(state.turn, "player_restored", None, None)
    else:
        council = replace(council, standing=HOLDER, leader_id=ch.challenger_id)
        home = state.sub(Territory).home_plaza_id
        if council.holder(player) is None and council.holder_at(home) is None:
            council = council.put_holder(
                PlazaHolder(home, player, state.turn, CONFIDENCE_NEUTRAL, seated=True)
            )
        item = log_item(
            state.turn,
            "leader_deposed",
            "person",
            ch.challenger_id,
            name=name_of(state, ch.challenger_id),
        )
    council = reseat(council, state.turn, cb, full=False)
    return state.with_sub(council), tuple(entries), (item,)


# --- a split (decisions 13 and 14) ----------------------------------------------------------------


def end_members(state: CoreState, person_ids: Iterable[int], reason: str) -> CoreState:
    """End these members' employments at once with `reason` (sim-core's records stay whole)."""
    h = holder_of(state)
    ids = set(person_ids)
    employments = tuple(
        replace(e, status="ended", end_turn=state.turn, end_reason=reason)
        if e.person_id in ids and e.entity_id == PLAYER_ORG_ID and e.status == "active"
        else e
        for e in h.employments
    )
    return tidy(commit(state, replace(h, employments=employments)))


def write_off_plaza(
    state: CoreState, data: GameData, plaza_id: int
) -> tuple[CoreState, list[LedgerEntry]]:
    """Sites and fronts in a plaza that split away leave the books at their book value, with
    no court record (decision 14)."""
    key = plaza_key(data, plaza_id)
    entries: list[LedgerEntry] = []
    supply = state.sub(Supply)
    for site in supply.sites:
        if site.plaza_id == plaza_id and site.book_value_cents > 0:
            entries.append(
                entry(
                    state.turn,
                    "Site lost in a split",
                    DIRTY_LOSSES,
                    DIRTY_SITES,
                    site.book_value_cents,
                    key,
                )
            )
    state = state.with_sub(
        replace(supply, sites=tuple(s for s in supply.sites if s.plaza_id != plaza_id))
    )
    books = state.sub(Books)
    for front in books.fronts_at(plaza_id):
        if front.book_value_cents > 0:
            entries.append(
                LedgerEntry(
                    state.turn,
                    PLAYER_ORG_ID,
                    "Front lost in a split",
                    (
                        LedgerLine(CLEAN_LOSSES, front.book_value_cents),
                        LedgerLine(CLEAN_FRONTS, -front.book_value_cents),
                    ),
                    book="clean",
                )
            )
        books = books.drop_front(front.id)
    return state.with_sub(books), entries


def split_away(state: CoreState, data: GameData, ch: Challenge) -> Outcome:
    """The challenger, every member working their plaza (the leader excepted) and the units
    assigned there leave; the plaza leaves the territory and is held by a new splinter."""
    plaza_id = ch.plaza_id
    where = _work_map(state)
    player = player_person(state)
    leaving = {ch.challenger_id} | {
        pid for pid, plaza in where.items() if plaza == plaza_id and pid != player
    }
    leaving.discard(leader_id_of(state.sub(Council), player))
    terr = state.sub(Territory)
    units = terr.units_at(plaza_id)
    state = end_members(state, leaving, SPLIT_REASON)
    state = state.with_sub(state.sub(Territory).drop(plaza_id))
    from simcore.org.actions import members_of
    from simcore.org.models import OrgState

    staff = active_member_ids(state)
    for unit_id in units:
        if unit_id not in {u.id for u in active_units(state)}:
            continue
        if members_of(state.sub(OrgState), unit_id, staff.__contains__):
            continue
        with contextlib.suppress(SimError):  # a unit with sub-units stays, empty
            state = apply_org_action(state, DissolveUnit(unit_id), data)
    state, entries = write_off_plaza(state, data, plaza_id)
    from plaza.sim.supply import tidy_sites

    state = tidy_sites(state)
    council = state.sub(Council).drop_holder(plaza_id)
    splinter = Splinter(
        id=council.next_splinter_id,
        leader_id=ch.challenger_id,
        plaza_id=plaza_id,
        members=len(leaving),
        split_turn=state.turn,
        challenge_id=ch.id,
    )
    council = replace(
        council, splinters=(*council.splinters, splinter), next_splinter_id=splinter.id + 1
    )
    council = reseat(council, state.turn, data.balance.council, full=False)
    item = log_item(
        state.turn,
        "crew_split",
        "plaza",
        plaza_id,
        name=name_of(state, ch.challenger_id),
        plaza=plaza_name(data, plaza_id),
        members=len(leaving),
    )
    return state.with_sub(council), tuple(entries), (item,)


# --- succession (ADR PL-0007 section 5; hooks for PL-M5 and PL-M18) -------------------------------


def succession_rating(state: CoreState, data: GameData, person_id: int) -> float:
    """Leadership (revealed midpoint) + confidence x weight (decision 15)."""
    person = state.sub(Members).person(person_id)
    if person is None:
        return 0.0
    lo, hi = revealed_mid(state, person, LEADERSHIP)
    holder = state.sub(Council).holder(person_id)
    confidence = CONFIDENCE_NEUTRAL if holder is None else holder.confidence
    return (lo + hi) / 2 + confidence * data.balance.council.succession_confidence_weight


def leader_lost(
    state: CoreState,
    data: GameData,
    cause: str,
    person_id: int | None = None,
    heirs: Mapping[int, float] | None = None,
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """The leader is captured or dies (`cause`: "capture" or "death"): the seated holders
    choose a successor with sim-core's `succeed`; with no holder, the best-rated member of
    holder rank; with nobody, a defined vacancy and game over. The successor's plaza returns
    to the leader and every confidence resets to the start value. Nothing calls this until
    PL-M5 (capture) and PL-M18 (death); repointing the organisation chart's root to the
    successor is theirs.

    PL-M5c: `person_id` is the person actually lost (default: the council's leader). When it
    is the player playing on as a deposed holder, the council's leader stays and the game
    ends (`player_captured`, Reece's decision of 2026-12-05).

    PL-M18 (ADR PL-0021 section 7): `heirs` maps each eligible adult heir (an active member at
    holder rank or above) to their rating bonus; they stand beside the seated holders. With no
    `heirs` the choice is PL-M6's, unchanged."""
    if cause not in ("capture", "death"):
        raise ValueError(f"unknown cause {cause!r}")
    cb = data.balance.council
    council = state.sub(Council)
    player = player_person(state)
    lost = leader_id_of(council, player) if person_id is None else person_id
    if lost != leader_id_of(council, player):
        if lost != player:
            raise ValueError(f"person {lost} is neither the leader nor the player")
        return player_lost(state, cause)
    state = end_members(state, (lost,), cause)
    was = council.holder(lost)
    if was is not None:
        council = council.drop_holder(was.plaza_id)
    active = active_member_ids(state)
    seated = [
        h.person_id for h in council.seated() if h.person_id in active and h.person_id != lost
    ]
    members_ = state.sub(Members)
    if seated:
        pool = seated
    else:
        pool = [
            pid
            for pid in sorted(active)
            if pid != lost
            and (p := members_.person(pid)) is not None
            and rank_at_least(data, p.level, cb.holder_min_rank)
        ]
    bonus = {pid: b for pid, b in (heirs or {}).items() if pid in active and pid != lost}
    pool = sorted({*pool, *bonus})
    body = Body(
        id=1,
        key="council",
        members=tuple(Member(pid, 1) for pid in sorted(pool)),
        leader_id=None,
        vacant_since=state.turn,
    )
    body = succeed(
        body,
        state.turn,
        lambda pid: succession_rating(state, data, pid) + bonus.get(pid, 0.0),
        eligible=pool,
    )
    if body.leader_id is None:
        council = replace(council, game_over=NO_SUCCESSOR, leader_id=0)
        state = state.with_sub(council).with_meta(status=GAME_OVER)
        return state, (log_item(state.turn, "no_successor", None, None, cause=cause),)
    successor = body.leader_id
    held = council.holder(successor)
    if held is not None:
        council = council.drop_holder(held.plaza_id)
    council = _reset_confidence(council, cb.confidence.start)
    council = replace(council, leader_id=successor, standing=LEADER)
    council = reseat(council, state.turn, cb, full=False)
    item = log_item(
        state.turn,
        "successor_chosen",
        "person",
        successor,
        name=name_of(state, successor),
        cause=cause,
    )
    return state.with_sub(council), (item,)


def player_lost(state: CoreState, cause: str) -> tuple[CoreState, tuple[LogItem, ...]]:
    """PL-M5c: the player, playing on as a deposed holder, is captured or dies. Their
    employment ends and their plaza leaves the council; the council's leader stays, and the
    game ends (`player_captured`): nobody is left for the player to play."""
    council = state.sub(Council)
    player = player_person(state)
    state = end_members(state, (player,), cause)
    mine = council.holder(player)
    if mine is not None:
        council = council.drop_holder(mine.plaza_id)
    council = replace(council, game_over=PLAYER_CAPTURED)
    state = state.with_sub(council).with_meta(status=GAME_OVER)
    return state, (log_item(state.turn, PLAYER_CAPTURED, None, None, cause=cause),)


# --- claims against the mandate (decision 11) -----------------------------------------------------


def _new_war_plazas(before: CoreState, after: CoreState, counted: set[int]) -> list[int]:
    """Plazas the player newly attacks in a war, not already counted as its claims."""
    from plaza.sim.conflict_state import Conflict

    def attacked(state: CoreState) -> set[int]:
        wars = state.sub(Conflict).active_wars()
        return {p for w in wars if w.attacker == PLAYER_ORG_ID for p in w.plazas}

    return sorted(attacked(after) - attacked(before) - counted)


def count_claims(
    before: CoreState, after: CoreState, data: GameData
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """After a territory action: each new claim counts against the year's mandate, and each
    beyond it costs every holder `over_mandate_shock` confidence. Then holders who lost their
    plaza lose it on the council (`reconcile`)."""
    council = after.sub(Council)
    if not council.started:
        after = ensure_council(after, data)
        council = after.sub(Council)
    old = {h.plaza_id for h in before.sub(Territory).holds if h.claim}
    new = [h.plaza_id for h in after.sub(Territory).holds if h.claim and h.plaza_id not in old]
    new += _new_war_plazas(before, after, set(new))  # PL-M7b: a war counts as a claim does
    logs: list[LogItem] = []
    year = year_of(after)
    if council.claims_year != year:
        council = replace(council, claims_year=year, claims=0)
    shock = data.balance.council.expansion.over_mandate_shock
    player = player_person(after)
    for plaza_id in new:
        council = replace(council, claims=council.claims + 1)
        if council.claims > council.mandate and council.holders:
            council = replace(
                council,
                holders=tuple(
                    h
                    if is_player_holder(council, h, player)
                    else replace(h, confidence=clamp_confidence(h.confidence - shock))
                    for h in council.holders
                ),
            )
            logs.append(
                log_item(
                    after.turn,
                    "claim_over_mandate",
                    "plaza",
                    plaza_id,
                    plaza=plaza_name(data, plaza_id),
                )
            )
    home = after.sub(Territory).home_plaza_id
    at_home = council.holder_at(home)
    if council.standing == LEADER and at_home is not None:  # the home plaza is the leader's
        council = council.drop_holder(home)
        logs.append(
            log_item(
                after.turn,
                "holder_lost_plaza",
                "plaza",
                home,
                name=name_of(after, at_home.person_id),
                plaza=plaza_name(data, home),
            )
        )
    after = after.with_sub(council)
    after, lost = reconcile(after, data)
    return after, (*logs, *lost)


# --- KPIs -----------------------------------------------------------------------------------------

TRIBUTE_KPI: Final = "tribute_cents"
HOLDERS_SHARE_KPI: Final = "holders_share_cents"
COUNCIL_PAYMENTS_KPI: Final = "council_payments_cents"
MEAN_CONFIDENCE_KPI: Final = "mean_confidence_tenths"
MONTHS_LOW_KPI: Final = "months_low"
SEATS_KPI: Final = "seats_filled"
RATE_KPI: Final = "tribute_rate_bp"


class CouncilKpis:
    """A `LedgerKpiProvider` (sim-core 0.4): the month's tribute and holders' share, council
    payments to date, mean confidence in tenths (None with no seat), months below the line,
    seats filled and the tribute rule."""

    key = "council"

    def ledger_kpis(
        self, state: CoreState, entity_id: int, balances: LedgerBalances
    ) -> Mapping[str, KpiValue]:
        council = state.sub(Council)
        this = [h for h in council.holders if h.last_turn == state.turn]
        seated = council.seated()
        player = player_person(state)
        body = [h for h in seated if not is_player_holder(council, h, player)]
        mean: float | None = None
        if body:
            weights = [max(1, h.weight) for h in body]
            mean = sum(h.confidence * w for h, w in zip(body, weights, strict=True)) / sum(weights)
        return {
            TRIBUTE_KPI: sum(h.tribute_cents for h in this),
            HOLDERS_SHARE_KPI: sum(h.share_cents for h in this),
            COUNCIL_PAYMENTS_KPI: account_balance(balances, entity_id, COUNCIL_PAYMENTS),
            MEAN_CONFIDENCE_KPI: None if mean is None else round(mean * 10),
            MONTHS_LOW_KPI: council.months_low,
            SEATS_KPI: len(seated),
            RATE_KPI: council.rate_bp,
        }


def by_person(holders: Iterable[PlazaHolder]) -> dict[int, PlazaHolder]:
    return {h.person_id: h for h in holders}


type Rating = Callable[[int], float]
