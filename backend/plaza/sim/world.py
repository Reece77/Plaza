"""The world after 2016 (PL-M13; ADR PL-0019): dated history to 2025, generated years after.

**Dated entries** are `policy_shocks.yaml`'s: each is news in the month it falls in, and the
agency answers the ones `agencies.yaml` lists (`plaza.sim.agency.apply_shocks`).

**Generated entries** come from `world_cycles.yaml`'s cycles, for `first_year` to `last_year`.
The calendar is a pure function of the save's seed and the data, recomputed where it is needed
and never stored: for each year in order, one stream `policy` (row 36) keyed `(year,)` at that
January, and for each kind in the file's order exactly four uniforms (start, month, variant,
outcome), whatever the outcomes, so a year's draws never depend on what happened. Cooldowns
and the eras already reached live only inside the loop. Nothing is drawn for a month before
`first_year`, so v1's window never touches the stream.

A generated entry's id is `seeded:<year>:<kind>:<n>` (0 its start, 1 its end), and the agency
records it among its applied shocks as it does a dated one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.kernel.calendar import YearMonth, ym_to_turn
from simcore.kernel.log import LogItem, inbox_item
from simcore.kernel.rng import RngFactory

from plaza.sim.data_models import GameData
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.world_cycles_data import BP, MONTHS, CycleEffect, CycleKind, DemandStep

DRAWS_PER_KIND: Final = 4  # tunable-exempt: start, month, variant, outcome (ADR PL-0019)
SEEDED: Final = "seeded"  # the id prefix of a generated entry
WORLD_ENTRY: Final = "world_entry"  # the report line's template
WORLD_NOTICE: Final = "world_notice"  # January of the first generated year

type Outcome = Literal["start", "end", "passed", "failed"]


@dataclass(frozen=True, slots=True)
class WorldEntry:
    """One generated entry: when, what it says, and what it does to the agency and demand."""

    id: str
    ym: tuple[int, int]
    kind: str
    group: str
    outcome: Outcome
    title: str
    budget_bp: int = 0
    pressure_bp: int = 0
    points: tuple[tuple[str, int], ...] = ()
    levels: tuple[tuple[str, int], ...] = ()  # (product, by_bp)
    demand: DemandStep | None = None  # a passing debate's step, from the next January


def is_generated(shock_id: str) -> bool:
    return shock_id.startswith(f"{SEEDED}:")


def _pick(weights: tuple[int, ...], u: float) -> int:
    """The index whose cumulative weight first exceeds `u` of the total."""
    total = sum(weights)
    mark = u * total
    acc = 0
    for i, w in enumerate(weights):
        acc += w
        if mark < acc:
            return i
    return len(weights) - 1


def _title(text: str, data: GameData, product: str | None = None) -> str:
    agency = data.agencies.agencies[0].name
    name = ""
    if product is not None:
        found = data.products.product(product)
        name = product if found is None else found.name.lower()
    out = text.replace("{agency}", f"the {agency}").replace("{product}", name)
    return out[:1].upper() + out[1:]


def _entry(
    kind: CycleKind,
    entry_id: str,
    ym: tuple[int, int],
    outcome: Outcome,
    title: str,
    effect: CycleEffect,
    picked: str | None = None,
) -> WorldEntry:
    levels = [(c.product, c.by_bp) for c in effect.levels]
    if picked is not None and effect.pick_by_bp:
        levels.append((picked, effect.pick_by_bp))
    return WorldEntry(
        id=entry_id,
        ym=ym,
        kind=kind.key,
        group=kind.group,
        outcome=outcome,
        title=title,
        budget_bp=effect.budget_bp,
        pressure_bp=effect.pressure_bp,
        points=tuple(sorted(effect.points.items())),
        levels=tuple(levels),
        demand=kind.demand if outcome == "passed" else None,
    )


def calendar(rng: RngFactory, data: GameData, start: YearMonth) -> tuple[WorldEntry, ...]:
    """Every generated entry from `first_year` to `last_year`, in date order (module
    docstring). `start` is the save's start month, which fixes each January's turn."""
    wc = data.world_cycles
    out: list[WorldEntry] = []
    next_year = {k.key: k.first_year for k in wc.kinds}
    started: set[str] = set()
    for year in range(wc.first_year, wc.last_year + 1):
        gen = rng.stream(ym_to_turn(year, 1, start), "policy", year)  # row 36, PL-0009
        draws = [float(gen.random()) for _ in range(DRAWS_PER_KIND * len(wc.kinds))]
        for i, kind in enumerate(wc.kinds):
            at = i * DRAWS_PER_KIND
            u_start, u_month, u_variant, u_outcome = draws[at : at + DRAWS_PER_KIND]
            eligible = year >= next_year[kind.key] and not (kind.once and kind.key in started)
            if not eligible or u_start * BP >= kind.chance_bp:
                continue
            started.add(kind.key)
            next_year[kind.key] = year + kind.lasts_years + kind.cooldown_years + 1
            month = 1 + min(MONTHS - 1, int(u_month * MONTHS))
            picked: str | None = None
            outcome: Outcome = "start"
            titles = kind.variants
            if kind.passes_bp is not None:
                passed = u_outcome * BP < kind.passes_bp
                outcome = "passed" if passed else "failed"
                titles = kind.variants if passed else kind.fail_variants
            elif kind.pick:
                picked = kind.pick[_pick(tuple(p.weight_bp for p in kind.pick), u_outcome)].product
            text = titles[_pick(tuple(1 for _ in titles), u_variant)]
            effect = kind.effect if outcome != "failed" else CycleEffect()
            out.append(
                _entry(
                    kind,
                    f"{SEEDED}:{year}:{kind.key}:0",
                    (year, month),
                    outcome,
                    _title(text, data, picked),
                    effect,
                    picked,
                )
            )
            end_year = year + kind.lasts_years
            if kind.lasts_years and end_year <= wc.last_year:
                end_text = kind.end_variants[_pick(tuple(1 for _ in kind.end_variants), u_variant)]
                out.append(
                    _entry(
                        kind,
                        f"{SEEDED}:{end_year}:{kind.key}:1",
                        (end_year, month),
                        "end",
                        _title(end_text, data),
                        kind.end_effect,
                    )
                )
    order = {k.key: i for i, k in enumerate(wc.kinds)}
    return tuple(sorted(out, key=lambda e: (e.ym, order[e.kind], e.id)))


def generated_years(data: GameData, ym: tuple[int, int]) -> bool:
    """Whether `ym` falls in the generated years (nothing is drawn before them)."""
    return ym[0] >= data.world_cycles.first_year


def entries_due(
    rng: RngFactory, data: GameData, start: YearMonth, ym: tuple[int, int]
) -> tuple[WorldEntry, ...]:
    """The generated entries dated up to `ym`; empty before the generated years."""
    if not generated_years(data, ym):
        return ()
    return tuple(e for e in calendar(rng, data, start) if e.ym <= ym)


def demand_factor_bp(entries: tuple[WorldEntry, ...], product: str, year: int) -> int:
    """The share of a product's held demand left in `year` after the passing debates' steps
    in `entries` (10,000 = untouched): each step compounds from the January after its debate,
    for its years."""
    factor = BP
    for e in entries:
        step = e.demand
        if step is None or step.product != product:
            continue
        first = e.ym[0] + 1
        steps = max(0, min(year, first + step.years - 1) - first + 1)
        for _ in range(steps):
            factor = factor * (BP - step.annual_decline_bp) // BP
    return factor


def world_month(
    rng: RngFactory, data: GameData, start: YearMonth, turn: int, ym: tuple[int, int]
) -> list[LogItem]:
    """The month's report lines: each dated entry falling in it, the notice in the first
    generated January, and each generated entry falling in it. Changes no state."""
    logs: list[LogItem] = []
    for shock in data.policy_shocks.shocks:
        if tuple(shock.ym) == ym:
            item = inbox_item(
                turn, PLAYER_ORG_ID, WORLD_ENTRY, entry=shock.id, title=shock.title, generated=0
            )
            logs.append(item)
    if not generated_years(data, ym):
        return logs
    if ym == (data.world_cycles.first_year, 1):
        logs.append(inbox_item(turn, PLAYER_ORG_ID, WORLD_NOTICE, notice=data.world_cycles.notice))
    for e in calendar(rng, data, start):
        if e.ym == ym:
            item = inbox_item(
                turn, PLAYER_ORG_ID, WORLD_ENTRY, entry=e.id, title=e.title, generated=1
            )
            logs.append(item)
    return logs
