"""Achievements (PL-M9d sub-task 8; TST M25's pattern).

Checked after each committed turn the player plays through the API or the CLI, and after an
answered event, outside the turn's transaction: a failed check never touches the save. Only
saves the profile recorded as started from New game earn, and only from their handover month;
practice saves, the scenario builder's months and test saves earn none. An achievement is
earned once per profile, so a replayed or reloaded month never awards twice. Every condition
reads shown values (KPI snapshots, the turn log, the save's status, the wars as the war page
lists them).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from plaza.presentation import profile
from plaza.presentation.data import (
    Achievement,
    ActiveAt,
    ActiveMonths,
    KpiAtLeast,
    KpiHeld,
    KpiPrefixCount,
    LogSeen,
    Presentation,
    StageAtLeast,
    Status,
    SuccessionOn,
    WarEnded,
)
from plaza.presentation.record import SaveRecord, read_record
from plaza.sim.data_models import GameData
from plaza.sim.state import PLAYER_ORG_ID

log = logging.getLogger(__name__)
SUCCESSOR = "successor_chosen"
WAR_ENDED = "war_ended"


@dataclass(frozen=True, slots=True)
class Earned:
    key: str
    title: str
    description: str
    turn: int
    date_label: str


def _num(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def last_played(rec: SaveRecord) -> int:
    """The last month played (the save's turn is the next to play while it is active)."""
    if rec.status != "active" and rec.ended_turn is not None:
        return rec.ended_turn
    return rec.turn - 1


def _held_runs(rec: SaveRecord, c: KpiHeld, data: GameData) -> dict[int, int]:
    """Months in a row, ending at each turn from the handover, that met the condition."""
    runs: dict[int, int] = {}
    run, prev = 0, None
    for turn, k in rec.snapshots:
        if turn < rec.start.handover_turn:
            continue
        value = _num(k.get(c.kpi))
        members = _num(k.get("members")) or 0
        ok = (
            value is not None
            and value <= c.at_most
            and data.balance.logistics.stage_of(members) >= c.min_stage
        )
        run = run + 1 if ok and prev is not None and turn == prev + 1 else (1 if ok else 0)
        prev = turn
        runs[turn] = run
    return runs


def first_turn(a: Achievement, rec: SaveRecord, data: GameData, lo: int, hi: int) -> int | None:
    """The first month in [lo, hi] that earns `a`, else None."""
    c = a.condition
    snaps = [(t, k) for t, k in rec.snapshots if lo <= t <= hi]
    lines = [ln for ln in rec.logs if lo <= ln.turn <= hi]
    if isinstance(c, LogSeen):
        for ln in lines:
            if ln.template not in c.templates:
                continue
            if c.subject_is_org and str(ln.params.get("subject")) != rec.org_name:
                continue
            if any((_num(ln.params.get(p)) or 0) < v for p, v in c.param_at_least.items()):
                continue
            return ln.turn
        return None
    if isinstance(c, KpiAtLeast):
        for t, k in snaps:
            v = _num(k.get(c.kpi))
            if v is None or v < c.value:
                continue
            if c.calendar_month is not None and rec.month_of(t) != c.calendar_month:
                continue
            return t
        return None
    if isinstance(c, KpiHeld):
        runs = _held_runs(rec, c, data)
        return next((t for t, _k in snaps if runs.get(t, 0) >= c.months), None)
    if isinstance(c, KpiPrefixCount):
        for t, k in snaps:
            n = sum(1 for key, v in k.items() if key.startswith(c.prefix) and (_num(v) or 0) > 0)
            if n >= c.at_least:
                return t
        return None
    if isinstance(c, StageAtLeast):
        stage = data.balance.logistics.stage_of
        return next((t for t, k in snaps if stage(_num(k.get("members")) or 0) >= c.stage), None)
    if isinstance(c, ActiveMonths):
        h = rec.start.handover_turn
        return next((t for t, _k in snaps if t - h + 1 >= c.months), None)
    if isinstance(c, ActiveAt):
        if c.start is not None and c.start != rec.start.start_id:
            return None
        target = rec.turn_of(*c.ym)
        return target if any(t == target for t, _k in snaps) else None
    if isinstance(c, Status):
        return hi if rec.status == c.status else None
    if isinstance(c, SuccessionOn):
        for ln in lines:
            if ln.template == SUCCESSOR and (
                rec.status == "active" or any(t > ln.turn for t, _k in rec.snapshots)
            ):
                return ln.turn
        return None
    if isinstance(c, WarEnded):
        wars = {w.id: w for w in rec.wars}
        for ln in lines:
            war = wars.get(ln.link_id) if ln.template == WAR_ENDED and ln.link_id else None
            if war is None:
                continue
            if c.reason_contains and c.reason_contains not in str(ln.params.get("reason", "")):
                continue
            if c.no_plaza_lost and any(taker != PLAYER_ORG_ID for _p, taker in war.taken):
                continue
            return ln.turn
        return None
    raise AssertionError(f"unknown condition {c!r}")


def evaluate(
    rec: SaveRecord, pres: Presentation, data: GameData, already: set[str], lo: int, hi: int
) -> list[Earned]:
    """Achievements not in `already` earned in [lo, hi] (never before the handover)."""
    lo = max(lo, rec.start.handover_turn)
    if hi < lo:
        return []
    out = []
    for a in pres.achievements:
        if a.key in already:
            continue
        turn = first_turn(a, rec, data, lo, hi)
        if turn is not None:
            out.append(Earned(a.key, a.title, a.description, turn, rec.date(turn)))
    return out


def check(
    path: Path,
    slug: str,
    save_dir: Path,
    pres: Presentation,
    data: GameData,
    name: str | None = None,
) -> list[Earned]:
    """Check the months played since the last check and record what they earned. Never
    raises: a failure is logged and nothing is recorded (the save is never touched)."""
    try:
        start = _start(path)
        prof = profile.load(save_dir, name)
        rec_saved = prof.eligible(slug, start)
        if rec_saved is None:
            return []
        rec = read_record(path, slug)
        lo, hi = int(rec_saved["checked_turn"]) + 1, last_played(rec)
        earned = evaluate(rec, pres, data, set(prof.earned), lo, hi)
        stamp = datetime.now(UTC).strftime("%Y-%m-%d")

        def _record(p: profile.Profile) -> None:
            saved = p.eligible(slug, start)
            if saved is None:
                return
            saved["checked_turn"] = max(int(saved["checked_turn"]), hi)
            for e in earned:
                p.earned.setdefault(
                    e.key,
                    {
                        "save": slug,
                        "token": start,
                        "turn": e.turn,
                        "date_label": e.date_label,
                        "real_date": stamp,
                        "start": rec.start.start_id,
                        "difficulty": rec.difficulty,
                        "seen": False,
                    },
                )

        profile.update(save_dir, _record, name)
        return earned
    except Exception:  # a check must never block play
        log.exception("achievement check failed for %s", slug)
        return []


def _start(path: Path) -> str:
    from plaza.db import saves

    return saves.save_start(path).token
