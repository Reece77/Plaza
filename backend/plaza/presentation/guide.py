"""The guided first year (PL-M9d sub-task 10; TST M29's pattern): twelve monthly steps from the
handover month, each marked done by a check on a shown value where one exists, or by hand.
The guide's state lives in the profile under the save's token (question 9), never in the save.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from plaza.presentation import profile
from plaza.presentation.data import GuideStep, KpiCheck, LogCheck, Presentation, SearchCheck
from plaza.presentation.record import SaveRecord

type StepState = Literal["done", "checked", "skipped", "open", "later"]


@dataclass(frozen=True, slots=True)
class StepView:
    index: int
    month: int
    date_label: str
    title: str
    text: str
    screen: str  # a help key
    path: str  # the screen's route
    state: StepState  # done by hand, done by its check, skipped, open now, or a later month
    checkable: bool  # a shown value can mark it done


@dataclass(frozen=True, slots=True)
class GuideView:
    eligible: bool  # the save was started from New game in this profile
    on: bool
    skipped: bool  # turned off for good
    current: int | None  # the step to show, None when every step is settled
    steps: list[StepView]


def passed(step: GuideStep, rec: SaveRecord, searches_open: bool) -> bool:
    """The step's check, on shown values from the handover month on."""
    lo = rec.start.handover_turn
    check = step.check
    if isinstance(check, LogCheck):
        return any(line.turn >= lo and line.template == check.template for line in rec.logs)
    if isinstance(check, KpiCheck):
        return any(turn >= lo and _positive(kpis.get(check.kpi)) for turn, kpis in rec.snapshots)
    if isinstance(check, SearchCheck):
        return searches_open
    return False


def _positive(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and value > 0


def _entry(prof: profile.Profile, token: str) -> dict[str, Any] | None:
    entry = prof.guide.get(token) if token else None
    return entry if isinstance(entry, dict) else None


def status(prof: profile.Profile, slug: str, token: str) -> tuple[bool, bool, bool]:
    """(eligible, on, skipped for good) from the profile alone, as `view` reads them."""
    entry = _entry(prof, token)
    eligible = entry is not None and prof.eligible(slug, token) is not None
    on = bool(entry and entry.get("on")) and eligible
    return eligible, on, bool(entry and entry.get("skipped"))


def view(
    rec: SaveRecord, pres: Presentation, prof: profile.Profile, searches_open: bool
) -> GuideView:
    token = rec.start.token
    entry = _entry(prof, token)
    eligible = entry is not None and prof.eligible(rec.slug, token) is not None
    done = set(entry.get("done", [])) if entry else set()
    skips = set(entry.get("skips", [])) if entry else set()
    elapsed = rec.turn - rec.start.handover_turn  # months played since the handover
    steps: list[StepView] = []
    for i, step in enumerate(pres.guide):
        state: StepState
        if i in done:
            state = "done"
        elif passed(step, rec, searches_open):
            state = "checked"
        elif i in skips:
            state = "skipped"
        elif step.month <= elapsed:
            state = "open"
        else:
            state = "later"
        entry_help = pres.help_entry(step.screen)
        steps.append(
            StepView(
                index=i,
                month=step.month,
                date_label=rec.date(rec.start.handover_turn + step.month),
                title=step.title,
                text=step.text,
                screen=step.screen,
                path=entry_help.path if entry_help else "/",
                state=state,
                checkable=step.check.kind != "none",
            )
        )
    current = next((s.index for s in steps if s.state == "open"), None)
    if current is None:
        current = next((s.index for s in steps if s.state == "later"), None)
    return GuideView(
        eligible=eligible,
        on=bool(entry and entry.get("on")) and eligible,
        skipped=bool(entry and entry.get("skipped")),
        current=current,
        steps=steps,
    )


@dataclass(frozen=True, slots=True)
class GuideChange:
    on: bool | None = None
    done: int | None = None  # a step marked done by hand
    skip: int | None = None  # a step skipped
    off_for_good: bool = False
    restart: bool = False  # replay from Help: every step open again, the guide on


def change(save_dir: Path, token: str, steps: int, c: GuideChange, name: str | None = None) -> None:
    """Apply `c` to the guide's state for the save with `token` (a no-op for a save the profile
    did not record)."""

    def _apply(p: profile.Profile) -> None:
        entry = _entry(p, token)
        if entry is None:
            return
        done = set(entry.get("done", []))
        skips = set(entry.get("skips", []))
        if c.restart:
            done, skips = set(), set()
            entry["on"], entry["skipped"] = True, False
        if c.on is not None:
            entry["on"] = c.on
            if c.on:
                entry["skipped"] = False
        if c.done is not None and 0 <= c.done < steps:
            done.add(c.done)
            skips.discard(c.done)
        if c.skip is not None and 0 <= c.skip < steps:
            skips.add(c.skip)
        if c.off_for_good:
            entry["on"], entry["skipped"] = False, True
        entry["done"], entry["skips"] = sorted(done), sorted(skips)

    profile.update(save_dir, _apply, name)
