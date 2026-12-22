"""Each precursor's controls and each substitution family's dates (PL-M12; ADR PL-0022).

A pure function of the data and the save's seed, recomputed and never stored. Dated controls
come from `precursor_eras.yaml`; from 2026 PL-M13's generated precursor controls
(`plaza.sim.world.calendar`) are added in date order: each reaches the newest group then in
trade for the product it drew (a listing the first time, a tightening after), lands
`generated_lands_months` later and prompts that product's next family. Before the generated
years the calendar is not read, so its stream is never touched.

`terms` gives a node's cost, scheduling risk and tracking in a month: `precursors.yaml`'s
constants plus every step landed by then, within the caps. No step lands before 2017
(`data_models._eras_problems`), so until then they are exactly the constants.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Final

from simcore.kernel.calendar import YearMonth, turn_to_ym
from simcore.state import CoreState

from plaza.sim import world
from plaza.sim.data_models import GameData
from plaza.sim.precursors.config import BP, GENERATED, StepKind
from plaza.sim.streams import rng_factory
from plaza.sim.world_data import RATING_MAX

type Month = tuple[int, int]

MONTHS: Final = 12  # tunable-exempt: the calendar
CONTROL_GROUP: Final = "precursor"  # world_cycles.yaml's group of precursor controls


@dataclass(frozen=True, slots=True)
class Step:
    """One control's effect on one node."""

    entry: str
    title: str
    kind: StepKind
    announced: Month
    lands: Month
    generated: bool = False


@dataclass(frozen=True, slots=True)
class Window:
    """A substitution family: who may research it from when, and when it opens to everyone.
    Both dates are None until a control prompts it."""

    family: str
    product: str
    nodes: tuple[str, ...]
    prompted_by: str
    research_from: Month | None = None
    opens: Month | None = None


@dataclass(frozen=True, slots=True)
class Terms:
    """A precursor's terms in a month."""

    cost_cents: int
    risk_bp: int
    tracking: int
    cost_bp: int  # of the base cost


@dataclass(frozen=True, slots=True)
class Timeline:
    steps: Mapping[str, tuple[Step, ...]]  # by node, in the order they land
    windows: Mapping[str, Window]  # by family
    window_of: Mapping[str, Window]  # by node

    def steps_of(self, node: str) -> tuple[Step, ...]:
        return self.steps.get(node, ())

    def in_trade(self, node: str, ym: Month) -> bool:
        """Whether the node's family may be researched by `ym` (always, for v1's nodes)."""
        window = self.window_of.get(node)
        if window is None:
            return True
        return window.research_from is not None and window.research_from <= ym

    def announced(self, family: str, ym: Month) -> bool:
        """Whether the family is known of by `ym` (always, for v1's families)."""
        window = self.windows.get(family)
        if window is None:
            return True
        return window.research_from is not None and window.research_from <= ym

    def any_announced(self, ym: Month) -> bool:
        return any(
            w.research_from is not None and w.research_from <= ym for w in self.windows.values()
        )


def add_months(ym: Month, months: int) -> Month:
    index = ym[0] * MONTHS + ym[1] - 1 + months
    return index // MONTHS, index % MONTHS + 1


def _families(data: GameData) -> dict[str, Window]:
    out: dict[str, Window] = {}
    for row in data.precursor_eras.families:
        family = data.process_families.by_key(row.family)
        assert family is not None, row.family
        out[row.family] = Window(row.family, family.product, family.accepts, row.prompted_by)
    return out


def _by_node(windows: Mapping[str, Window]) -> dict[str, Window]:
    return {node: w for w in windows.values() for node in w.nodes}


def _dated(data: GameData) -> tuple[dict[str, list[Step]], dict[str, Window]]:
    """The dated controls' steps and the families they prompt."""
    bal, eras = data.balance.eras, data.precursor_eras
    windows = _families(data)
    steps: dict[str, list[Step]] = {}
    rows = []
    for control in eras.controls:
        shock = data.policy_shocks.shock(control.entry)
        assert shock is not None, control.entry
        lands = control.lands or shock.in_force_ym or shock.ym
        rows.append((lands, control, Step(shock.id, shock.title, control.step, shock.ym, lands)))
    for key, window in windows.items():
        if window.prompted_by == GENERATED:
            continue
        lands = next(s.lands for _, c, s in rows if c.entry == window.prompted_by)
        shock = data.policy_shocks.shock(window.prompted_by)
        assert shock is not None
        windows[key] = replace(
            window, research_from=shock.ym, opens=add_months(lands, bal.opens_months)
        )
    synthetic = {
        node
        for f in data.process_families.families
        for node in f.accepts
        if (p := data.precursors.by_key(node)) is not None and p.kind == "precursor"
    }
    named_later = {n.node for n in eras.nodes}
    for lands, control, step in sorted(rows, key=lambda r: r[0]):
        if control.scope is None:
            reached = control.nodes
        else:  # every synthetic precursor a list has reached by then, in id order
            reached = tuple(
                p.key
                for p in sorted(data.precursors.precursors, key=lambda p: p.id)
                if p.key in synthetic
                and p.available_from is not None
                and p.available_from <= lands
                and control.region in (None, p.source_region)
                and (
                    p.key not in named_later
                    or any(s.kind == "listing" and s.lands <= lands for s in steps.get(p.key, ()))
                )
            )
        for node in reached:
            steps.setdefault(node, []).append(step)
    return steps, windows


def _generated(
    data: GameData, seed: int, start: YearMonth, steps: dict[str, list[Step]],
    windows: dict[str, Window],
) -> None:  # fmt: skip
    """Add the generated controls, in date order (module docstring)."""
    bal = data.balance.eras
    ladders: dict[str, list[str]] = {}
    for key, window in windows.items():
        ladders.setdefault(window.product, []).append(key)
    for entry in world.calendar(rng_factory(seed), data, start):
        if entry.group != CONTROL_GROUP or not entry.levels:
            continue
        ladder = ladders.get(entry.levels[-1][0], [])
        dated = [k for k in ladder if (r := windows[k].research_from) and r <= entry.ym]
        if not dated:
            continue
        lands = add_months(entry.ym, bal.generated_lands_months)
        for node in windows[dated[-1]].nodes:
            listed = any(s.kind == "listing" for s in steps.get(node, ()))
            kind: StepKind = "tightening" if listed else "listing"
            steps.setdefault(node, []).append(
                Step(entry.id, entry.title, kind, entry.ym, lands, generated=True)
            )
        waiting = [k for k in ladder if windows[k].research_from is None]
        if waiting:
            windows[waiting[0]] = replace(
                windows[waiting[0]],
                research_from=entry.ym,
                opens=add_months(lands, bal.opens_months),
            )


@lru_cache(maxsize=32)
def _timeline(data: GameData, seed: int | None, start: YearMonth) -> Timeline:
    if not data.balance.eras.enabled:
        off = _families(data)
        return Timeline({}, off, _by_node(off))
    steps, windows = _dated(data)
    if seed is not None:
        _generated(data, seed, start, steps, windows)
    kept = {k: tuple(sorted(v, key=lambda s: (s.lands, s.announced))) for k, v in steps.items()}
    return Timeline(kept, windows, _by_node(windows))


def ym_of(state: CoreState) -> Month:
    return turn_to_ym(state.turn, state.meta.start_ym)


def timeline(state: CoreState, data: GameData) -> Timeline:
    """The save's timeline. Before the generated years it holds only the dated controls."""
    generated = world.generated_years(data, ym_of(state))
    return _timeline(data, state.meta.master_seed if generated else None, state.meta.start_ym)


def terms(data: GameData, line: Timeline, node: str, ym: Month) -> Terms:
    """The node's terms in `ym`: its constants and every step landed by then, capped."""
    base = data.precursors.by_key(node)
    assert base is not None, node
    bal = data.balance.eras
    cost_bp, risk, tracking = BP, base.scheduling_risk_bp, base.tracking
    for step in line.steps_of(node):
        add = bal.step(step.kind)
        if add is None or step.lands > ym:
            continue
        cost_bp += add.cost_bp
        risk += add.risk_bp
        tracking += add.tracking
    cost_bp = min(cost_bp, bal.cost_cap_bp)
    return Terms(
        cost_cents=base.cost_cents if cost_bp == BP else base.cost_cents * cost_bp // BP,
        risk_bp=min(risk, max(bal.risk_cap_bp, base.scheduling_risk_bp)),
        tracking=min(tracking, max(RATING_MAX, base.tracking)),
        cost_bp=cost_bp,
    )


@dataclass(frozen=True, slots=True)
class EraNow:
    """The timeline at one month: what the engine reads a node's terms from."""

    data: GameData
    line: Timeline
    ym: Month

    def terms(self, node: str) -> Terms:
        return terms(self.data, self.line, node, self.ym)

    def landing(self, node: str) -> tuple[Step, ...]:
        """The steps that land on the node this month."""
        return tuple(s for s in self.line.steps_of(node) if s.lands == self.ym)


def era_now(state: CoreState, data: GameData) -> EraNow:
    return EraNow(data, timeline(state, data), ym_of(state))


# --- families' dates ------------------------------------------------------------------------


def opens_ym(state: CoreState, data: GameData, family: str) -> Month | None:
    """The month a process family opens to everyone (None: no control has prompted it yet)."""
    window = timeline(state, data).windows.get(family)
    if window is not None:
        return window.opens
    fam = data.process_families.by_key(family)
    return None if fam is None else fam.available_from


def open_to_all(state: CoreState, data: GameData, family: str) -> bool:
    opens = opens_ym(state, data, family)
    return opens is not None and ym_of(state) >= opens


# --- names (ADR PL-0008) ---------------------------------------------------------------------


def listed_step(line: Timeline, node: str) -> Step | None:
    """The control whose list first names the node."""
    return next((s for s in line.steps_of(node) if s.kind == "listing"), None)


def shown_name(data: GameData, line: Timeline, node: str, ym: Month) -> str:
    """The node's name as the game may show it in `ym`: generic until the month a public list
    names it, and generic for good when a generated control lists it."""
    base = data.precursors.by_key(node)
    assert base is not None, node
    naming = data.precursor_eras.naming(node)
    if naming is None:
        return base.name
    step = listed_step(line, node)
    if step is None or step.announced > ym:
        return naming.unlisted
    if step.generated:
        return f"Precursors listed in {step.announced[0]}, generated"
    return base.name


def named(data: GameData, line: Timeline, node: str, ym: Month) -> bool:
    """Whether a public list has reached the node by `ym`."""
    if data.precursor_eras.naming(node) is None:
        return True
    step = listed_step(line, node)
    return step is not None and step.announced <= ym
