"""The Chronicle, "what brought us down" and statistics (PL-M9d sub-tasks 4, 5 and 7).

Pure functions of a `SaveRecord` (what the screens already show) and the presentation data.
The Chronicle reuses lines the game already wrote: the turn log in the Inbox's words and the
events' stored titles; `chronicle.yaml` adds only headings and joining sentences. Nothing here
reads a hidden value, draws, or writes.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from typing import Any, Final

from plaza.presentation.data import Presentation
from plaza.presentation.record import SaveRecord
from plaza.sim.data_models import GameData
from plaza.sim.heat import BAND_NAMES
from plaza.sim.rivals import members_band

MEMBERS: Final = "members"
PLAZAS: Final = "plazas_held"
CONTESTED: Final = "plazas_contested"
HEAT: Final = "org_heat_band"
PRESS: Final = "press_band"
DIRTY: Final = "dirty_cash_cents"
CLEAN: Final = "clean_cash_cents"
TAX: Final = "plaza_tax_cents"
SALES: Final = "sales_cents"
GAME_OVER: Final = "game_over"


# --- the Chronicle ------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Entry:
    turn: int
    date_label: str
    category: str
    headline: str
    major: bool
    link_kind: str | None
    link_id: int | None
    before_handover: bool
    source: str  # the log template, `stage`, `storyline` or `critical`


def _int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def stage_entries(rec: SaveRecord, pres: Presentation, data: GameData) -> list[Entry]:
    """The first month at each stage higher than any before (spec 3's thresholds, read from
    `balance.yaml`, unchanged)."""
    labels = {s.stage: s.label for s in pres.chronicle.stages}
    text = pres.chronicle.text.stage_reached
    out: list[Entry] = []
    best = 1
    for turn, kpis in rec.snapshots:
        members = _int(kpis.get(MEMBERS))
        stage = data.balance.logistics.stage_of(members)
        if stage > best:
            best = stage
            headline = text.format(stage=stage, label=labels[stage], members=members)
            out.append(
                _entry(
                    rec, turn, pres.chronicle.stage_category, headline, True, None, None, "stage"
                )
            )
    return out


def _entry(
    rec: SaveRecord,
    turn: int,
    category: str,
    headline: str,
    major: bool,
    link_kind: str | None,
    link_id: int | None,
    source: str,
) -> Entry:
    return Entry(
        turn=turn,
        date_label=rec.date(turn),
        category=category,
        headline=headline,
        major=major,
        link_kind=link_kind,
        link_id=link_id,
        before_handover=turn < rec.start.handover_turn,
        source=source,
    )


def _about_us(
    template: str,
    params: dict[str, Any],
    link_kind: str | None,
    link_id: int | None,
    wars: set[int],
    org_name: str,
) -> bool:
    """Rivals' own wars and alliances reach the turn log too (World news tells them); the
    Chronicle keeps the organisation's: a war it is in, an alliance it is party to."""
    if link_kind == "war":
        return link_id in wars
    if template.startswith("alliance_"):
        return org_name in {str(v) for v in params.values()}
    return True


def chronicle(rec: SaveRecord, pres: Presentation, data: GameData) -> list[Entry]:
    """Every entry, oldest first (by month, then the order the game wrote them)."""
    ch = pres.chronicle
    sources = {s.template: s for s in ch.sources}
    keyed: list[tuple[int, int, int, Entry]] = []
    ours = {w.id for w in rec.wars}
    # One entry per template a month: the first line, and how many more like it (the agency's
    # December warnings name every member it watches, one line each).
    groups: dict[tuple[int, str], list[tuple[int, Entry]]] = {}
    for line in rec.logs:
        src = sources.get(line.template)
        if src is None or not _about_us(
            line.template, line.params, line.link_kind, line.link_id, ours, rec.org_name
        ):
            continue
        text = line.text()
        if not text:
            continue
        entry = _entry(
            rec,
            line.turn,
            src.category,
            text,
            src.major,
            line.link_kind,
            line.link_id,
            line.template,
        )
        groups.setdefault((line.turn, line.template), []).append((line.id, entry))
    for (turn, _), lines in groups.items():
        first_id, entry = min(lines, key=lambda le: le[0])
        if len(lines) > 1:
            headline = ch.text.more_like_it.format(headline=entry.headline, count=len(lines) - 1)
            entry = replace(entry, headline=headline)
        keyed.append((turn, 1, first_id, entry))
    for e in stage_entries(rec, pres, data):
        keyed.append((e.turn, 0, 0, e))
    stories = {s.id: s for s in rec.storylines}
    endings = set(ch.storyline_endings)
    for ev in rec.events:
        if ev.template_id in endings:
            story = stories.get(ev.storyline_id) if ev.storyline_id is not None else None
            started = rec.date(story.started_turn) if story is not None else rec.date(ev.turn)
            headline = ch.text.storyline_ended.format(title=ev.title, started=started)
            entry = _entry(
                rec, ev.turn, ch.storyline_category, headline, True, "event", ev.id, "storyline"
            )
        elif ev.severity == "critical":
            headline = ch.text.critical_event.format(title=ev.title)
            entry = _entry(
                rec, ev.turn, ch.critical_category, headline, True, "event", ev.id, "critical"
            )
        else:
            continue
        keyed.append((ev.turn, 2, ev.id, entry))
    keyed.sort(key=lambda k: (k[0], k[1], k[2]))
    return [k[3] for k in keyed]


def filtered(
    entries: list[Entry], year: int | None, category: str | None, major: bool, rec: SaveRecord
) -> list[Entry]:
    return [
        e
        for e in entries
        if (year is None or rec.year_of(e.turn) == year)
        and (category is None or e.category == category)
        and (not major or e.major)
    ]


# --- what brought us down -----------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Peak:
    what: str
    value: int
    turn: int
    date_label: str
    line: str


@dataclass(frozen=True, slots=True)
class Loss:
    reason: str
    count: int
    line: str


@dataclass(frozen=True, slots=True)
class CurvePoint:
    turn: int
    date_label: str
    members: int
    plazas: int
    heat_band: str
    dirty_cash_cents: int
    clean_cash_cents: int


@dataclass(frozen=True, slots=True)
class Downfall:
    title: str
    end_turn: int
    end_label: str
    end_line: str
    chain_heading: str
    chain: list[Entry]
    peak_heading: str
    peaks: list[Peak]
    losses_heading: str
    losses: list[Loss]
    curves_heading: str
    curves: list[CurvePoint]


def _revenue(kpis: dict[str, Any]) -> int:
    return _int(kpis.get(SALES))


def downfall(rec: SaveRecord, pres: Presentation, data: GameData) -> Downfall | None:
    """The page for a game that ended with no one to lead (PL-0007 section 5); None otherwise."""
    if rec.status != GAME_OVER:
        return None
    ch, text = pres.chronicle, pres.chronicle.text
    end = rec.ended_turn if rec.ended_turn is not None else max(rec.turn - 1, 0)
    reasons = [ln for ln in rec.logs if ln.template in text.reasons]
    reason = text.reasons[reasons[-1].template] if reasons else text.unknown_reason
    first = end - ch.downfall_months
    chain = [
        e
        for e in chronicle(rec, pres, data)
        if first <= e.turn <= end and e.category in ch.downfall_categories
    ]
    peaks: list[Peak] = []
    for label, read in (
        ("Members", lambda k: _int(k.get(MEMBERS))),
        ("Plazas held", lambda k: _int(k.get(PLAZAS))),
        ("Monthly revenue", _revenue),
    ):
        best = max(rec.snapshots, key=lambda s: (read(s[1]), -s[0]), default=None)
        if best is None:
            continue
        value = read(best[1])
        shown = f"${value // 100:,}" if label == "Monthly revenue" else f"{value:,}"
        peaks.append(
            Peak(
                label,
                value,
                best[0],
                rec.date(best[0]),
                text.peak_line.format(what=label, value=shown, date=rec.date(best[0])),
            )
        )
    counts: Counter[str] = Counter()
    for ln in rec.logs:
        if ln.template not in ch.loss_templates:
            continue
        counts[
            "deserted" if ln.template == "member_deserted" else str(ln.params.get("reason", "left"))
        ] += 1
    losses = [
        Loss(r, n, text.loss_line.format(reason=r.capitalize(), count=n))
        for r, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    ]
    curves = [
        CurvePoint(
            turn=t,
            date_label=rec.date(t),
            members=_int(k.get(MEMBERS)),
            plazas=_int(k.get(PLAZAS)),
            heat_band=BAND_NAMES[min(_int(k.get(HEAT)), len(BAND_NAMES) - 1)],
            dirty_cash_cents=_int(k.get(DIRTY)),
            clean_cash_cents=_int(k.get(CLEAN)),
        )
        for t, k in rec.snapshots
    ]
    return Downfall(
        title=text.downfall_title,
        end_turn=end,
        end_label=rec.date(end),
        end_line=text.downfall_end.format(date=rec.date(end), reason=reason),
        chain_heading=text.downfall_chain,
        chain=chain,
        peak_heading=text.downfall_peak,
        peaks=peaks,
        losses_heading=text.downfall_losses,
        losses=losses,
        curves_heading=text.downfall_curves,
        curves=curves,
    )


# --- statistics ---------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Month:
    turn: int
    date_label: str
    year: int
    before_handover: bool
    members: int
    stage: int
    size_band: str  # the organisation's, by the rule rivals are shown with
    plazas_held: int
    plazas_contested: int
    heat_band: int  # 0 low .. 4 extreme
    press_band: int
    dirty_cash_cents: int
    clean_cash_cents: int
    plaza_tax_cents: int
    revenue_cents: dict[str, int]  # by product key


@dataclass(frozen=True, slots=True)
class RivalPoint:
    turn: int
    date_label: str
    size_band: str
    strength_low: str | None  # None before the monthly record (older saves)
    strength_high: str | None
    plazas: int
    status: str


@dataclass(frozen=True, slots=True)
class RivalSeries:
    rival_id: int
    name: str
    points: list[RivalPoint]


@dataclass(frozen=True, slots=True)
class CompareRival:
    rival_id: int
    name: str
    plazas: int
    size_band: str
    strength_low: str | None
    strength_high: str | None
    wars_with_us: int  # wars between the organisation and this rival that year


@dataclass(frozen=True, slots=True)
class CompareYear:
    year: int
    turn: int  # the month read: the year's last played month
    plazas: int
    size_band: str
    rivals: list[CompareRival]


@dataclass(frozen=True, slots=True)
class Statistics:
    products: list[tuple[str, str]]  # (key, name)
    heat_bands: list[str]
    months: list[Month]
    rivals: list[RivalSeries]
    comparison: list[CompareYear]


def _months(rec: SaveRecord, data: GameData, first: int, last: int) -> list[Month]:
    keys = [p.key for p in data.products.products]
    out = []
    for turn, k in rec.snapshots:
        if not first <= turn <= last:
            continue
        members = _int(k.get(MEMBERS))
        out.append(
            Month(
                turn=turn,
                date_label=rec.date(turn),
                year=rec.year_of(turn),
                before_handover=turn < rec.start.handover_turn,
                members=members,
                stage=data.balance.logistics.stage_of(members),
                size_band=members_band(members),
                plazas_held=_int(k.get(PLAZAS)),
                plazas_contested=_int(k.get(CONTESTED)),
                heat_band=_int(k.get(HEAT)),
                press_band=_int(k.get(PRESS)),
                dirty_cash_cents=_int(k.get(DIRTY)),
                clean_cash_cents=_int(k.get(CLEAN)),
                plaza_tax_cents=_int(k.get(TAX)),
                revenue_cents={p: _int(k.get(f"{SALES}.{p}")) for p in keys},
            )
        )
    return out


def _rival_series(rec: SaveRecord, first: int, last: int) -> list[RivalSeries]:
    by_rival: dict[int, RivalSeries] = {}
    monthly_from = min((r.turn for r in rec.rivals), default=None)
    for y in rec.rival_years:  # older saves: PL-M7a's December rows before the monthly record
        turn = rec.turn_of(y.year, 12)
        if monthly_from is not None and turn >= monthly_from:
            continue
        if not first <= turn <= last:
            continue
        s = by_rival.setdefault(y.org_id, RivalSeries(y.org_id, y.name, []))
        s.points.append(
            RivalPoint(turn, rec.date(turn), y.members_band, None, None, y.plazas, "active")
        )
    for r in rec.rivals:
        if not first <= r.turn <= last:
            continue
        s = by_rival.setdefault(r.rival_id, RivalSeries(r.rival_id, r.name, []))
        s.points.append(
            RivalPoint(
                r.turn,
                rec.date(r.turn),
                r.size_band,
                r.strength_low,
                r.strength_high,
                r.plazas,
                r.status,
            )
        )
    for s in by_rival.values():
        s.points.sort(key=lambda p: p.turn)
    return [by_rival[k] for k in sorted(by_rival)]


def _comparison(
    rec: SaveRecord, months: list[Month], rivals: list[RivalSeries]
) -> list[CompareYear]:
    last_of_year: dict[int, Month] = {}
    for m in months:
        last_of_year[m.year] = m
    out = []
    for year in sorted(last_of_year):
        m = last_of_year[year]
        row: list[CompareRival] = []
        for s in rivals:
            pts = [p for p in s.points if p.turn <= m.turn and rec.year_of(p.turn) == year]
            if not pts:
                continue
            p = pts[-1]
            wars = sum(
                1
                for w in rec.wars
                if s.rival_id in (w.attacker, w.defender)
                and rec.year_of(w.opened_turn) <= year
                and (w.ended_turn < 0 or rec.year_of(w.ended_turn) >= year)
            )
            row.append(
                CompareRival(
                    s.rival_id, s.name, p.plazas, p.size_band, p.strength_low, p.strength_high, wars
                )
            )
        out.append(CompareYear(year, m.turn, m.plazas_held, m.size_band, row))
    return out


def statistics(
    rec: SaveRecord, data: GameData, first: int | None = None, last: int | None = None
) -> Statistics:
    lo = first if first is not None else -(10**6)
    hi = last if last is not None else 10**6
    months = _months(rec, data, lo, hi)
    rivals = _rival_series(rec, lo, hi)
    return Statistics(
        products=[(p.key, p.name) for p in data.products.products],
        heat_bands=list(BAND_NAMES),
        months=months,
        rivals=rivals,
        comparison=_comparison(rec, months, rivals),
    )
