"""The group's month (PL-M19 sub-tasks 4 and 5; ADR PL-0018), in the `checks` slot after the
leader's: businesses whose front is gone are written off; each clock runs or goes back to 0;
the trace draws; the review checks every condition, and at its end an undiscovered case on the
leader comes to light; then nearness, the traceable share and the trace's chance are read for
next month.

One stream, `asset_trace`, key (entity_id,): two uniforms a month while the group has a
business (whether a trace lands, then which business, weighted by value). With no group the
phase only keeps each December's marks and draws nothing.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState
from simcore.turn import TurnContext

from plaza.sim.agency_state import Enforcement
from plaza.sim.books import CLEAN
from plaza.sim.books_state import Books
from plaza.sim.council_state import LEADER, Council
from plaza.sim.data_models import GameData
from plaza.sim.fronts import CLEAN_LOSSES, FRONT_DIM, entry
from plaza.sim.legitimacy.actions import ASSETS
from plaza.sim.legitimacy.config import BP
from plaza.sim.legitimacy.rules import (
    MONTHS_PER_YEAR,
    broken,
    hidden_cases,
    refreshed,
    running_mark,
    value_cents,
)
from plaza.sim.legitimacy.state import NEVER, Business, Legitimacy, ResetCause
from plaza.sim.seizure import seize_business
from plaza.sim.state import LAWFUL_EXIT, PLAYER_ORG_ID, is_active
from plaza.sim.structure import player_person
from plaza.sim.supply import log_item


@dataclass(slots=True)
class _Month:
    state: CoreState
    entries: list[LedgerEntry]
    logs: list[LogItem]

    def log(self, template: str, front_id: int | None = None, **params: object) -> None:
        link = ("legitimacy", PLAYER_ORG_ID) if front_id is None else ("front", front_id)
        self.logs.append(log_item(self.state.turn, template, *link, **params))  # type: ignore[arg-type]


def _write_off(m: _Month) -> None:
    """A front lost elsewhere this month (seized, or its plaza split away) takes its levels:
    they leave the books as a loss."""
    group, books = m.state.sub(Legitimacy), m.state.sub(Books)
    for b in group.businesses:
        if books.front(b.front_id) is not None:
            continue
        if b.built_cents > 0:
            dims = ((FRONT_DIM, str(b.front_id)),)
            m.entries.append(
                entry(
                    m.state.turn, "Business lost", CLEAN_LOSSES, ASSETS, b.built_cents, CLEAN, dims
                )
            )
        group = group.drop(b.front_id)
        m.log("business_lost", b.front_id, front=b.front_id)
    m.state = m.state.with_sub(group)


def _broken_by(state: CoreState, b: Business) -> ResetCause:
    """Why this month was not clean, from what the player can see; "" when it was."""
    front = state.sub(Books).front(b.front_id)
    assert front is not None
    if front.last_turn == state.turn and front.last_audited:
        return "audit"
    case = state.sub(Enforcement).open_on("front", b.front_id)
    if case is not None and case.discovered:
        return "case"
    return "frozen" if state.turn < front.frozen_until else ""


def _clocks(m: _Month) -> None:
    group = m.state.sub(Legitimacy)
    for b in group.businesses:
        cause = _broken_by(m.state, b)
        if not cause:
            group = group.put(replace(b, clean_months=b.clean_months + 1))
            continue
        if b.clean_months > 0:
            m.log("clean_clock_reset", b.front_id, front=b.front_id, cause=cause)
        group = group.put(replace(b, clean_months=0, reset_turn=m.state.turn, reset_cause=cause))
    m.state = m.state.with_sub(group)


def _trace(m: _Month, rng: RngFactory, data: GameData) -> None:
    group = m.state.sub(Legitimacy)
    if not group.businesses:
        return
    turn = m.state.turn
    gen = rng.stream(turn, "asset_trace", PLAYER_ORG_ID)
    lands, which = float(gen.random()), float(gen.random())
    values = [(b, value_cents(m.state, b)) for b in group.businesses]
    total = sum(v for _b, v in values)
    if total <= 0 or lands * BP >= group.trace_chance_bp:
        return
    mark, picked = which * total, values[-1][0]
    for b, value in values:
        if mark < value:
            picked = b
            break
        mark -= value
    taken = seize_business(m.state, picked.front_id, data.balance.legitimacy.trace.seized_bp)
    m.entries += taken.entries
    m.logs += taken.log
    group = taken.state.sub(Legitimacy)
    hit = group.business(picked.front_id)
    assert hit is not None
    hit = replace(hit, clean_months=0, reset_turn=turn, reset_cause="trace")
    group = replace(
        group.put(hit), trace_turn=turn, trace_front=hit.front_id, trace_cents=taken.seized
    )
    m.state = taken.state.with_sub(group)


def _fail(m: _Month, data: GameData, causes: tuple[str, ...]) -> None:
    turn = m.state.turn
    wait = turn + 1 + data.balance.legitimacy.wait_months
    m.state = m.state.with_sub(
        m.state.sub(Legitimacy).end_review(turn, "failed", causes, wait_until=wait)
    )
    m.log("exit_failed", causes=",".join(causes))


def _surface(m: _Month) -> bool:
    """An undiscovered case on the leader comes to light at the review's end."""
    hidden = hidden_cases(m.state)
    enf = m.state.sub(Enforcement)
    for pc in hidden:
        enf = enf.put_case(replace(pc, discovered_turn=m.state.turn))
    m.state = m.state.with_sub(enf)
    return bool(hidden)


def _review(m: _Month, data: GameData) -> None:
    group = m.state.sub(Legitimacy)
    if not group.in_review:
        return
    same = player_person(m.state) == group.review_leader
    if not is_active(m.state) or not same or m.state.sub(Council).standing != LEADER:
        _fail(m, data, ("leader",))
        return
    missing = broken(m.state, data)
    if missing:
        _fail(m, data, missing)
        return
    turn = m.state.turn
    if turn + 1 - group.review_turn < data.balance.legitimacy.review_months:
        return
    if _surface(m):
        _fail(m, data, ("hidden_case",))
        return
    group = replace(group.end_review(turn, "complete"), exit_turn=turn)
    m.state = m.state.with_sub(group).with_meta(status=LAWFUL_EXIT)
    m.log("exit_complete")


def legitimacy_phase(ctx: TurnContext, rng: RngFactory, data: GameData) -> TurnContext:
    m = _Month(ctx.state, [], [])
    group = m.state.sub(Legitimacy)
    turn = m.state.turn
    now = running_mark(turn, ctx.balances)
    if group.founded:
        _write_off(m)
        _clocks(m)
        _trace(m, rng, data)
        _review(m, data)
        m.state = refreshed(m.state, data, now)
    if turn_to_ym(turn, m.state.meta.start_ym)[1] == MONTHS_PER_YEAR:
        group = m.state.sub(Legitimacy)
        keep = data.balance.legitimacy.trace.window_years + 1
        m.state = m.state.with_sub(replace(group, marks=(*group.marks, now)[-keep:]))
    if m.state is ctx.state:
        return ctx
    return ctx.with_state(m.state).post(*m.entries).log(*m.logs)


__all__ = ["NEVER", "legitimacy_phase"]
