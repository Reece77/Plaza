"""The presentation data (PL-M9d sub-task 1): `backend/plaza/data/presentation/*.yaml`.

Read and validated outside `plaza.sim` and outside `GameData`, at the API's and the CLI's start:
an unknown screen, glossary term, log template, KPI key or condition kind fails at start-up.
Nothing here is read by the game; the numbers are presentation thresholds only.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Final, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator
from simcore.kernel.errors import InvalidDataError

from plaza.config import get_settings

FOLDER: Final = "presentation"
STAGES: Final = (1, 2, 3, 4)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- glossary.yaml ------------------------------------------------------------------------------


class Term(_Strict):
    key: str
    term: str
    definition: str
    screens: tuple[str, ...] = ()  # help keys of the screens that show it
    related: tuple[str, ...] = ()  # other terms' keys


# --- help.yaml ----------------------------------------------------------------------------------


class HelpEntry(_Strict):
    key: str
    title: str
    path: str  # the route, as App.tsx writes it ("/", "/game/:slug/territory")
    shows: str  # what the screen shows
    decide: str  # what can be decided there
    terms: tuple[str, ...] = ()


# --- guide.yaml ---------------------------------------------------------------------------------


class NoCheck(_Strict):
    kind: Literal["none"]


class LogCheck(_Strict):
    kind: Literal["log_seen"]
    template: str


class KpiCheck(_Strict):
    kind: Literal["kpi_positive"]
    kpi: str


class SearchCheck(_Strict):
    kind: Literal["search_open"]


GuideCheck = Annotated[NoCheck | LogCheck | KpiCheck | SearchCheck, Field(discriminator="kind")]


class GuideStep(_Strict):
    month: int = Field(ge=0, le=11)  # months after the handover (0: the first month)
    title: str
    text: str
    screen: str  # a help key
    check: GuideCheck


# --- achievements.yaml --------------------------------------------------------------------------


class LogSeen(_Strict):
    kind: Literal["log_seen"]
    templates: tuple[str, ...]  # any of them
    subject_is_org: bool = False  # the line's `subject` is the organisation's own name
    param_at_least: dict[str, int] = {}  # numeric params at or above


class KpiAtLeast(_Strict):
    kind: Literal["kpi_at_least"]
    kpi: str
    value: int
    calendar_month: int | None = Field(default=None, ge=1, le=12)  # only in this month


class KpiHeld(_Strict):
    kind: Literal["kpi_held"]
    kpi: str
    at_most: int  # the KPI at or below this value...
    months: int = Field(ge=1)  # ...for this many months in a row
    min_stage: int = Field(default=1, ge=1, le=4)  # each of them at this stage or above


class KpiPrefixCount(_Strict):
    kind: Literal["kpi_prefix_count"]
    prefix: str  # e.g. "sales_cents."
    at_least: int  # this many keys above zero in one month


class StageAtLeast(_Strict):
    kind: Literal["stage_at_least"]
    stage: int = Field(ge=2, le=4)


class ActiveMonths(_Strict):
    kind: Literal["active_months"]
    months: int = Field(ge=1)  # months played as active since the handover


class ActiveAt(_Strict):
    kind: Literal["active_at"]
    ym: tuple[int, int]  # active in this month
    start: str | None = None  # only from this start ("standard" or a start id)


class Status(_Strict):
    kind: Literal["status"]
    status: Literal["campaign_complete", "lawful_exit"]


class SuccessionOn(_Strict):
    kind: Literal["succession_on"]  # a successor chosen, and the save still active


class WarEnded(_Strict):
    kind: Literal["war_ended"]
    reason_contains: str | None = None  # e.g. "truce"
    no_plaza_lost: bool = False  # the organisation lost no plaza in that war


Condition = Annotated[
    LogSeen
    | KpiAtLeast
    | KpiHeld
    | KpiPrefixCount
    | StageAtLeast
    | ActiveMonths
    | ActiveAt
    | Status
    | SuccessionOn
    | WarEnded,
    Field(discriminator="kind"),
]


class Achievement(_Strict):
    key: str
    title: str
    description: str
    hidden: bool = False  # shown as "???" until earned
    condition: Condition


# --- chronicle.yaml -----------------------------------------------------------------------------


class Category(_Strict):
    key: str
    label: str


class ChronicleSource(_Strict):
    template: str  # a turn-log template
    category: str
    major: bool = False  # a turning point


class StageLabel(_Strict):
    stage: int = Field(ge=1, le=4)
    label: str


class ChronicleText(_Strict):
    stage_reached: str  # {stage}, {label}, {members}
    storyline_ended: str  # {title}, {started}
    critical_event: str  # {title}
    more_like_it: str  # {headline}, {count}: lines of one kind in one month, as one entry
    before_handover: str
    downfall_title: str
    downfall_end: str  # {date}, {reason}
    downfall_chain: str
    downfall_peak: str
    downfall_losses: str
    downfall_curves: str
    peak_line: str  # {what}, {value}, {date}
    loss_line: str  # {reason}, {count}
    reasons: dict[str, str]  # end reasons by log template
    unknown_reason: str


class Chronicle(_Strict):
    categories: tuple[Category, ...]
    sources: tuple[ChronicleSource, ...]
    storyline_category: str
    critical_category: str
    stage_category: str
    stages: tuple[StageLabel, ...]
    storyline_endings: tuple[str, ...]  # event template ids that end a storyline
    downfall_categories: tuple[str, ...]  # the chain reads these
    downfall_months: int = Field(ge=1)  # how far back the chain reaches
    loss_templates: tuple[str, ...]  # members lost, by the line's `reason`
    text: ChronicleText

    @model_validator(mode="after")
    def _check(self) -> Chronicle:
        keys = {c.key for c in self.categories}
        named = [s.category for s in self.sources] + [
            self.storyline_category,
            self.critical_category,
            self.stage_category,
            *self.downfall_categories,
        ]
        bad = sorted(set(named) - keys)
        if bad:
            raise ValueError(f"chronicle: unknown categories {bad}")
        if sorted(s.stage for s in self.stages) != list(STAGES):
            raise ValueError("chronicle.stages must label stages 1-4")
        return self


# --- starts.yaml --------------------------------------------------------------------------------


class Start(_Strict):
    id: str
    name: str
    description: str
    handover_ym: tuple[int, int]  # the first month the player plays
    stage: int = Field(ge=2, le=4)  # the stage reached at the handover
    recruit_to: int = Field(ge=1)  # the builder's headcount (members, the leader included)
    seed_tries: int = Field(ge=1)  # the seed asked for, then derived seeds
    seed_step: int = Field(ge=1)  # derived seeds: seed + step x k


class Starts(_Strict):
    standard: str  # the label of a standard (January 2006) game
    starts: tuple[Start, ...]


# --- the whole ----------------------------------------------------------------------------------


class Presentation(_Strict):
    glossary: tuple[Term, ...]
    help: tuple[HelpEntry, ...]
    guide: tuple[GuideStep, ...]
    achievements: tuple[Achievement, ...]
    chronicle: Chronicle
    starts: Starts

    def term(self, key: str) -> Term | None:
        return next((t for t in self.glossary if t.key == key), None)

    def help_entry(self, key: str) -> HelpEntry | None:
        return next((h for h in self.help if h.key == key), None)

    def start(self, start_id: str) -> Start | None:
        return next((s for s in self.starts.starts if s.id == start_id), None)

    def achievement(self, key: str) -> Achievement | None:
        return next((a for a in self.achievements if a.key == key), None)


def _read(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _unique(name: str, keys: list[str]) -> None:
    dupes = sorted({k for k in keys if keys.count(k) > 1})
    if dupes:
        raise ValueError(f"{name}: duplicate keys {dupes}")


def check_presentation(
    p: Presentation, templates: set[str], kpis: set[str] | None = None
) -> list[str]:
    """Cross-checks against the game: every named screen, term, log template and KPI exists.
    `templates` are the turn log's templates the inbox renders; `kpis` the snapshot's keys and
    prefixes (`sales_cents.`), or None to skip the KPI checks."""
    problems: list[str] = []
    terms = {t.key for t in p.glossary}
    screens = {h.key for h in p.help}
    for t in p.glossary:
        problems += [f"glossary {t.key}: unknown screen {s}" for s in t.screens if s not in screens]
        problems += [f"glossary {t.key}: unknown term {r}" for r in t.related if r not in terms]
    for h in p.help:
        problems += [f"help {h.key}: unknown term {t}" for t in h.terms if t not in terms]

    def kpi_known(key: str) -> bool:
        if kpis is None:
            return True
        return key in kpis or any(key.startswith(k) for k in kpis if k.endswith("."))

    for step in p.guide:
        if step.screen not in screens:
            problems.append(f"guide month {step.month}: unknown screen {step.screen}")
        c = step.check
        if isinstance(c, LogCheck) and c.template not in templates:
            problems.append(f"guide month {step.month}: unknown template {c.template}")
        if isinstance(c, KpiCheck) and not kpi_known(c.kpi):
            problems.append(f"guide month {step.month}: unknown KPI {c.kpi}")
    for a in p.achievements:
        cond = a.condition
        if isinstance(cond, LogSeen):
            problems += [
                f"achievement {a.key}: unknown template {t}"
                for t in cond.templates
                if t not in templates
            ]
        if isinstance(cond, (KpiAtLeast, KpiHeld)) and not kpi_known(cond.kpi):
            problems.append(f"achievement {a.key}: unknown KPI {cond.kpi}")
        if isinstance(cond, KpiPrefixCount) and kpis is not None and cond.prefix not in kpis:
            problems.append(f"achievement {a.key}: unknown KPI prefix {cond.prefix}")
        if isinstance(cond, ActiveAt) and cond.start not in (
            None,
            "standard",
            *(s.id for s in p.starts.starts),
        ):
            problems.append(f"achievement {a.key}: unknown start {cond.start}")
    problems += [
        f"chronicle: unknown template {s.template}"
        for s in p.chronicle.sources
        if s.template not in templates
    ]
    problems += [
        f"chronicle: unknown loss template {t}"
        for t in p.chronicle.loss_templates
        if t not in templates
    ]
    problems += [
        f"chronicle: unknown reason template {t}"
        for t in p.chronicle.text.reasons
        if t not in templates
    ]
    return problems


def load_presentation(data_dir: Path) -> Presentation:
    folder = data_dir / FOLDER
    try:
        raw = {
            "glossary": _read(folder / "glossary.yaml")["terms"],
            "help": _read(folder / "help.yaml")["screens"],
            "guide": _read(folder / "guide.yaml")["steps"],
            "achievements": _read(folder / "achievements.yaml")["achievements"],
            "chronicle": _read(folder / "chronicle.yaml"),
            "starts": _read(folder / "starts.yaml"),
        }
        p = Presentation.model_validate(raw)
        _unique("glossary", [t.key for t in p.glossary])
        _unique("help", [h.key for h in p.help])
        _unique("achievements", [a.key for a in p.achievements])
        _unique("starts", [s.id for s in p.starts.starts])
        _unique("guide", [str(s.month) for s in p.guide])
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise InvalidDataError(f"presentation data: {exc}") from exc
    return p


@lru_cache(maxsize=1)
def presentation() -> Presentation:
    return load_presentation(get_settings().data_dir)
