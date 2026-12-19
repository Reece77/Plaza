"""The `delegates` phase: each area's owner's month (PL-M17; ADR PL-0017 sections 3-8; TST
formulas.md 40.2-40.5, PATTERN from TST `backend/tst/sim/automation/run.py` at `47e366d9`).

In the decisions slot, after `world_and_policy_shocks` and before `answers`, so an owner's
moves land where the player's would and an owner answers a routine event before it falls to
its first choice. In order:

1. Waiting proposals past their month expire (counted as declined, "expired").
2. An owner who can no longer own their area returns it to the player (a log line).
3. Each owner spends `automation.owner_energy` on their areas in the player's priority order;
   an area the energy does not reach has no month ("no time").
4. sim-core's `run_areas` draws each owned area's quality on stream `automation`, keyed (area
   index in key order, entity id): one draw per owned area-month, nothing else drawn here.
   Quality at or above `automation.right_from` is a right month; below it, the area's mistake.
5. Each area, in priority order, makes its rule's moves through the dispatcher: an ordinary
   move whose commitment is under the owner's limit is made at once while the month's total
   stays within `monthly_limit_mult` x the limit; a one-off, or an ordinary move at or above
   the limit, becomes a proposal (at most one new one an area a month, none for a move
   declined or expired within `cooloff_months`, none that the dispatcher would refuse).
6. Each owner who answers events answers the open, non-critical events of their area's
   categories by their scored choices (`automation.event_weights`).
7. The area's month and its owner's record are kept.

With nothing automated and no proposal waiting the phase returns at once: nothing drawn,
nothing written, the v1 game.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from typing import Any, Final

from simcore.events.models import EventsState, GameEvent
from simcore.interfaces import AreaContext, AreaOutcome, run_areas
from simcore.kernel.errors import SimError
from simcore.kernel.log import LogItem, inbox_item
from simcore.state import CoreState
from simcore.turn import TurnContext

from plaza.sim.automation import owners as own
from plaza.sim.automation.config import AREA_KEYS, AreaDef
from plaza.sim.automation.moves import commitment, kind_of, params_of
from plaza.sim.automation.rules import RULES, Look, Move
from plaza.sim.automation.state import (
    WAITING,
    AreaMonth,
    AreaSetting,
    Automation,
    Line,
    Proposal,
)
from plaza.sim.books_month import dirty_cash_of
from plaza.sim.data_models import GameData
from plaza.sim.events_actions import AnswerEvent
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import AUTOMATION_STREAM

MONTHS_PER_YEAR: Final = 12  # tunable-exempt: a calendar year
SEQ: Final = 0  # tunable-exempt: an owner's moves draw nothing on the dispatcher's own stream
CRITICAL: Final = "critical"
RETURNED: Final = "automation_returned"  # the log template of an area handed back


@dataclass(frozen=True, slots=True)
class _Quality:
    """An `AreaRule` that only notes the owner's month quality: the moves are made after
    `run_areas`, in the player's priority order, with the month's running balances."""

    key: str
    sink: dict[str, float] = field(compare=False)

    def month(self, ctx: AreaContext) -> AreaOutcome:
        self.sink[self.key] = ctx.quality
        return AreaOutcome(ctx.state)


def year_of(turn: int) -> int:
    """The turn of the first month of the campaign year `turn` falls in (turn 0 is January)."""
    return turn - turn % MONTHS_PER_YEAR


def _record(auto: Automation, person_id: int, area: str, turn: int, **more: int) -> Automation:
    rec = auto.record(person_id, area, year_of(turn))
    changes = {k: getattr(rec, k) + v for k, v in more.items()}
    return auto.put_record(replace(rec, **changes))


# --- 1. expiry and 2. eligibility ------------------------------------------------------------


def expire(auto: Automation, turn: int) -> Automation:
    for p in auto.waiting():
        if p.expires_turn <= turn:
            auto = auto.put_proposal(replace(p, status="expired", answered_turn=turn))
            auto = _record(auto, p.owner_id, p.area, turn, expired=1)
    return auto


def recheck(
    state: CoreState, data: GameData, auto: Automation, turn: int
) -> tuple[Automation, list[LogItem]]:
    """An owner who left, was promoted to leader or lost the seat or role that let them own
    the area hands it back: Manage myself."""
    logs: list[LogItem] = []
    for setting in auto.automated():
        assert setting.owner_id is not None
        area = data.automation.area(setting.key)
        if own.owner_kind(state, data, area, setting.owner_id) is not None:
            continue
        auto = auto.put_setting(replace(setting, owner_id=None))
        item = inbox_item(turn, PLAYER_ORG_ID, RETURNED, area=area.label)
        logs.append(item)
    return auto, logs


# --- 3. energy and 4. quality -------------------------------------------------------------------


def order(data: GameData, auto: Automation) -> list[AreaSetting]:
    """The automated areas in the player's priority order (then the areas' own order)."""
    return sorted(auto.automated(), key=lambda s: (s.priority, AREA_KEYS.index(s.key)))


def with_time(data: GameData, auto: Automation) -> tuple[list[AreaSetting], set[str]]:
    """The areas each owner's energy reaches, in priority order, and the ones it does not."""
    left: dict[int, int] = {}
    reached: list[AreaSetting] = []
    short: set[str] = set()
    energy = data.balance.automation.owner_energy
    for s in order(data, auto):
        assert s.owner_id is not None
        need = data.automation.area(s.key).energy
        have = left.get(s.owner_id, energy)
        if need > have:
            short.add(s.key)
            continue
        left[s.owner_id] = have - need
        reached.append(s)
    return reached, short


def qualities(ctx: TurnContext, data: GameData, reached: list[AreaSetting]) -> dict[str, float]:
    """Each reached area's quality this month, from sim-core's `run_areas`."""
    sink: dict[str, float] = {}
    rules = [_Quality(k, sink) for k in AREA_KEYS]  # all five: the index is the key order's
    skills = {}
    for s in reached:
        assert s.owner_id is not None
        area = data.automation.area(s.key)
        skills[(PLAYER_ORG_ID, s.key)] = own.skill_share(ctx.state, data, area, s.owner_id)
    run_areas(
        ctx.state,
        rules,
        skills,
        ctx.rng,
        AUTOMATION_STREAM,
        spread=data.balance.automation.spread,
    )
    return sink


# --- 5. moves -----------------------------------------------------------------------------------


def _apply(ctx: TurnContext, data: GameData, action: Any) -> tuple[CoreState, Any] | None:
    """The move through the dispatcher, or None when it is refused."""
    from plaza.sim.actions import apply_action

    try:
        out = apply_action(
            ctx.state, action, data, ctx.rng, SEQ, dirty_cash_of(ctx.balances), ctx.balances
        )
    except SimError:
        return None
    return out.state, out


def _cooled(auto: Automation, area: str, move: tuple[str, Any], turn: int, months: int) -> bool:
    for p in auto.proposals:
        if p.area != area or p.move != move:
            continue
        if p.status == WAITING:
            return True
        answered = p.answered_turn
        if (
            p.status in ("declined", "expired")
            and answered is not None
            and turn - answered < months
        ):
            return True
    return False


@dataclass(slots=True)
class _Month:
    """An area's month as it is made."""

    setting: AreaSetting
    area: AreaDef
    committed: int = 0
    decisions: int = 0
    proposals: list[int] = field(default_factory=list)
    lines: list[Line] = field(default_factory=list)
    events: list[int] = field(default_factory=list)
    over_budget: bool = False


def _propose(
    ctx: TurnContext, data: GameData, m: _Month, move: Move, amount: int, one_off: bool
) -> TurnContext:
    bal = data.balance.automation
    auto = ctx.state.sub(Automation)
    kind = kind_of(type(move.action))
    params = params_of(move.action)
    if m.proposals or _cooled(auto, m.area.key, (kind, params), ctx.turn, bal.cooloff_months):
        return ctx
    if _apply(ctx, data, move.action) is None:  # the dispatcher would refuse it: not proposed
        return ctx
    owner = m.setting.owner_id
    assert owner is not None
    proposal = Proposal(
        id=0,
        area=m.area.key,
        owner_id=owner,
        turn=ctx.turn,
        expires_turn=ctx.turn + bal.proposal_months,
        action_kind=kind,
        params=params,
        commitment_cents=amount,
        one_off=one_off,
        text=move.text,
    )
    m.proposals.append(auto.next_proposal_id)
    auto = _record(auto.add_proposal(proposal), owner, m.area.key, ctx.turn, proposals=1)
    return ctx.with_state(ctx.state.with_sub(auto))


def make_moves(ctx: TurnContext, data: GameData, m: _Month, moves: Iterable[Move]) -> TurnContext:
    limit = m.setting.limit_cents
    cap = limit * data.balance.automation.monthly_limit_mult
    for move in moves:
        kind = kind_of(type(move.action))
        one_off = kind in m.area.one_off
        if not one_off and kind not in m.area.ordinary:
            raise AssertionError(f"{m.area.key} cannot make a {kind!r} move")
        amount = commitment(ctx.state, data, move.action, ctx.balances)
        if one_off or (amount > 0 and amount >= limit):
            ctx = _propose(ctx, data, m, move, amount, one_off)
            continue
        if m.committed + amount > cap:
            m.over_budget = True
            continue
        done = _apply(ctx, data, move.action)
        if done is None:
            continue
        state, out = done
        logs = tuple(replace(i, in_digest=True) for i in out.log)
        ctx = ctx.with_state(state).post(*out.entries).log(*logs)
        m.committed += amount
        m.decisions += 1
        m.lines.append(Line(move.text, amount, kind))
    return ctx


# --- 6. routine events --------------------------------------------------------------------------


def score(data: GameData, event: GameEvent, key: str) -> float:
    choice = event.choice(key)
    assert choice is not None
    weights = data.balance.automation.event_weights
    return sum(weights.get(e.type, 0.0) * e.value for e in choice.effects)


def pick(data: GameData, event: GameEvent, right: bool) -> str:
    """The best-scored choice, ties broken toward the first (the cautious answer); on a weak
    month the second best (the brief's stated mistake)."""
    keys = [c.key for c in event.choices]
    ranked = sorted(keys, key=lambda k: (-score(data, event, k), keys.index(k)))
    return ranked[0] if right or len(ranked) == 1 else ranked[1]


def _spend(event: GameEvent, key: str) -> int:
    choice = event.choice(key)
    assert choice is not None
    out = sum(-e.value for e in choice.effects if e.type == "cash" and e.value < 0)
    return int(out * event.cash_base_cents)


def answer_events(ctx: TurnContext, data: GameData, m: _Month, right: bool) -> TurnContext:
    if not m.setting.answer_events or not data.balance.events.enabled:
        return ctx
    for event in ctx.state.sub(EventsState).open_events(PLAYER_ORG_ID):
        if event.severity == CRITICAL or event.category not in m.area.event_categories:
            continue
        if not event.choices or event.turn > ctx.turn:
            continue
        key = pick(data, event, right)
        spend = _spend(event, key)
        if spend >= m.setting.limit_cents or m.committed + spend > (
            m.setting.limit_cents * data.balance.automation.monthly_limit_mult
        ):
            continue  # left to the player, or to its first choice
        done = _apply(ctx, data, AnswerEvent(event.id, key))
        if done is None:
            continue
        state, out = done
        logs = tuple(replace(i, in_digest=True) for i in out.log)
        ctx = ctx.with_state(state).post(*out.entries).log(*logs)
        m.committed += spend
        m.events.append(event.id)
    return ctx


# --- 7. the month kept --------------------------------------------------------------------------


def keep(auto: Automation, data: GameData, turn: int, m: _Month, no_time: bool) -> Automation:
    owner = m.setting.owner_id
    assert owner is not None
    month = AreaMonth(
        turn=turn,
        area=m.area.key,
        owner_id=owner,
        decisions=m.decisions,
        committed_cents=m.committed,
        proposals=tuple(m.proposals),
        lines=tuple(m.lines),
        events_answered=tuple(m.events),
        no_time=no_time,
        over_budget=m.over_budget,
    )
    auto = auto.put_month(month)
    return _record(
        auto,
        owner,
        m.area.key,
        turn,
        months=1,
        decisions=m.decisions,
        events_answered=len(m.events),
    )


def prune(auto: Automation, data: GameData, turn: int) -> Automation:
    """Months past `months_kept`, records past `record_years` and proposals answered over a
    year ago (past every cool-off) are dropped."""
    bal = data.balance.automation
    months = tuple(m for m in auto.months if turn - m.turn < bal.months_kept)
    first_year = year_of(turn) - (bal.record_years - 1) * MONTHS_PER_YEAR
    records = tuple(r for r in auto.records if r.year >= first_year)
    horizon = max(bal.cooloff_months, MONTHS_PER_YEAR)
    proposals = tuple(
        p
        for p in auto.proposals
        if p.status == WAITING or p.answered_turn is None or turn - p.answered_turn < horizon
    )
    return replace(auto, months=months, records=records, proposals=proposals)


def delegates_phase(ctx: TurnContext) -> TurnContext:
    """1a. The owners' month (PL-M17)."""
    data = ctx.data
    assert isinstance(data, GameData)
    auto = ctx.state.sub(Automation)
    if not auto.any_automated and not auto.waiting():
        return ctx
    turn = ctx.turn
    auto = expire(auto, turn)
    auto, logs = recheck(ctx.state, data, auto, turn)
    ctx = ctx.with_state(ctx.state.with_sub(auto)).log(*logs)
    reached, short = with_time(data, auto)
    quality = qualities(ctx, data, reached)
    right_from = data.balance.automation.right_from
    for setting in order(data, auto):
        area = data.automation.area(setting.key)
        m = _Month(setting, area)
        if setting.key not in short:
            right = quality[setting.key] >= right_from
            assert setting.owner_id is not None
            look = Look(ctx.state, data, ctx.balances, setting, setting.owner_id, right)
            ctx = make_moves(ctx, data, m, RULES[setting.key](look))
            ctx = answer_events(ctx, data, m, right)
        kept = keep(ctx.state.sub(Automation), data, turn, m, setting.key in short)
        ctx = ctx.with_state(ctx.state.with_sub(kept))
    auto = prune(ctx.state.sub(Automation), data, turn)
    return ctx.with_state(ctx.state.with_sub(auto))
