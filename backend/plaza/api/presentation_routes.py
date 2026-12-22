"""The presentation API (PL-M9d): the Chronicle, the downfall page, statistics, the profile and
its achievements, the guide, help, the glossary and the scenario starts with their build jobs.

Every response is read from what the screens already show (SC-0008): KPI snapshots (bands for
heat and press, counts, cents posted), the turn log and the events' stored words, and the rival
record built from `plaza.sim.rivals_views`. None carries a hidden value. Nothing here writes to
a save except the scenario builder, which plays through the ordinary save path.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from itertools import count
from pathlib import Path
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.presentation import achievements as ach
from plaza.presentation import guide as guide_mod
from plaza.presentation import history, profile, starts
from plaza.presentation.data import check_presentation, presentation
from plaza.presentation.errors import JobNotFoundError, NotGameOverError, UnknownStartError
from plaza.presentation.record import current_state, read_record
from plaza.sim.errors import SaveExistsError
from plaza.sim.recruitment import Recruitment
from plaza.sim.rivals import MEMBERS_BANDS
from plaza.sim.rivals_holdings import BANDS as STRENGTH_BANDS

# --- models ---------------------------------------------------------------------------------------


class ChronicleEntryOut(BaseModel):
    turn: int
    date_label: str
    year: int
    category: str
    headline: str
    major: bool  # a turning point
    link_kind: str | None
    link_id: int | None
    before_handover: bool  # a month the builder played, before the player took charge


class CategoryOut(BaseModel):
    key: str
    label: str


class ChronicleOut(BaseModel):
    categories: list[CategoryOut]
    years: list[int]
    handover_turn: int
    before_handover_label: str
    entries: list[ChronicleEntryOut]  # oldest first


class PeakOut(BaseModel):
    what: str
    value: int
    turn: int
    date_label: str
    line: str


class LossOut(BaseModel):
    reason: str
    count: int
    line: str


class CurvePointOut(BaseModel):
    turn: int
    date_label: str
    members: int
    plazas: int
    heat_band: str
    dirty_cash_cents: int
    clean_cash_cents: int


class DownfallOut(BaseModel):
    title: str
    end_turn: int
    end_label: str
    end_line: str
    chain_heading: str
    chain: list[ChronicleEntryOut]
    peak_heading: str
    peaks: list[PeakOut]
    losses_heading: str
    losses: list[LossOut]
    curves_heading: str
    curves: list[CurvePointOut]


class ProductOut(BaseModel):
    key: str
    name: str


class RevenueOut(BaseModel):
    product: str
    cents: int


class MonthOut(BaseModel):
    turn: int
    date_label: str
    year: int
    before_handover: bool
    members: int
    stage: int
    size_band: str
    plazas_held: int
    plazas_contested: int
    heat_band: int  # 0 low .. 4 extreme; `heat_bands` names them
    press_band: int
    dirty_cash_cents: int
    clean_cash_cents: int
    plaza_tax_cents: int
    revenue: list[RevenueOut]


class RivalPointOut(BaseModel):
    turn: int
    date_label: str
    size_band: str
    strength_low: str | None  # None before the monthly record (saves older than schema v17)
    strength_high: str | None
    plazas: int
    status: str


class RivalSeriesOut(BaseModel):
    rival_id: int
    name: str
    points: list[RivalPointOut]


class CompareRivalOut(BaseModel):
    rival_id: int
    name: str
    plazas: int
    size_band: str
    strength_low: str | None
    strength_high: str | None
    wars_with_us: int


class CompareYearOut(BaseModel):
    year: int
    turn: int
    date_label: str
    plazas: int
    size_band: str
    rivals: list[CompareRivalOut]


class StatisticsOut(BaseModel):
    products: list[ProductOut]
    heat_bands: list[str]
    strength_bands: list[str]
    size_bands: list[str]
    handover_turn: int
    months: list[MonthOut]
    rivals: list[RivalSeriesOut]
    comparison: list[CompareYearOut]


class EarnedOut(BaseModel):
    key: str
    title: str


class ProfileOut(BaseModel):
    name: str
    earned: int
    total: int
    unseen: int
    games_started: int


class AchievementOut(BaseModel):
    key: str
    title: str  # "???" for a secret one not yet earned
    description: str
    secret: bool  # shown as "???" until earned
    earned: bool
    save: str | None
    date_label: str | None  # the game month it was earned
    real_date: str | None
    start: str | None
    difficulty: str | None
    seen: bool


class AchievementsOut(BaseModel):
    profile: str
    achievements: list[AchievementOut]


class SeenIn(BaseModel):
    keys: list[str]


class TermOut(BaseModel):
    key: str
    term: str
    definition: str
    screens: list[str]
    related: list[str]


class GlossaryOut(BaseModel):
    terms: list[TermOut]


class HelpOut(BaseModel):
    key: str
    title: str
    path: str
    shows: str
    decide: str
    terms: list[str]


class HelpListOut(BaseModel):
    screens: list[HelpOut]


class GuideStepOut(BaseModel):
    index: int
    month: int
    date_label: str
    title: str
    text: str
    screen: str
    path: str
    state: Literal["done", "checked", "skipped", "open", "later"]
    checkable: bool


class GuideOut(BaseModel):
    eligible: bool
    on: bool
    skipped: bool
    current: int | None
    steps: list[GuideStepOut]


class GuideIn(BaseModel):
    on: bool | None = None
    done: int | None = None
    skip: int | None = None
    off_for_good: bool = False
    restart: bool = False


class StartOut(BaseModel):
    id: str
    name: str
    description: str
    date_label: str
    stage: int


class StartsOut(BaseModel):
    standard: str
    starts: list[StartOut]
    guide_default: bool  # on for the profile's first game


class StartGameIn(BaseModel):
    start: str
    slug: str = Field(min_length=1, max_length=63)
    org_name: str = Field(min_length=1, max_length=120)
    leader_name: str = Field(min_length=1, max_length=120)
    background: str
    difficulty: str | None = None
    ironman: bool = False
    seed: int | None = Field(default=None, ge=0, le=2**64 - 1)
    leader_age: int | None = None
    guide: bool | None = None  # None: the profile's default


class JobOut(BaseModel):
    id: int
    kind: Literal["start"]
    status: Literal["running", "done", "failed"]
    month: int  # months played so far
    months: int  # months to play
    seed: int | None  # the seed being played
    slug: str
    code: str | None  # on failure
    message: str | None


# --- helpers --------------------------------------------------------------------------------------


def _folder() -> Path:
    return get_settings().resolved_save_dir()


def entry_out(e: history.Entry, year: int) -> ChronicleEntryOut:
    return ChronicleEntryOut(
        turn=e.turn,
        date_label=e.date_label,
        year=year,
        category=e.category,
        headline=e.headline,
        major=e.major,
        link_kind=e.link_kind,
        link_id=e.link_id,
        before_handover=e.before_handover,
    )


def earned_now(path: Path, slug: str) -> list[EarnedOut]:
    """Check achievements after a committed month or an answer (never raises)."""
    found = ach.check(path, slug, _folder(), presentation(), loader.game_data())
    return [EarnedOut(key=e.key, title=e.title) for e in found]


def record_new_game(path: Path, slug: str, guide: bool | None) -> None:
    """A save started from New game: eligible for achievements and the guide."""
    start = saves.save_start(path)
    folder = _folder()
    on = profile.first_game(folder) if guide is None else guide
    profile.record_save(
        folder,
        slug,
        token=start.token,
        start=start.start_id,
        handover_turn=start.handover_turn,
        guide=on,
    )


def known_templates() -> set[str]:
    """Every turn-log template the Inbox renders (`recruitment_api.render`'s set)."""
    from plaza.api import recruitment_api as r

    mods = (r.terr, r.sup, r.books, r.lg, r.council, r.heat, r.agency, r.war, r.imports)
    return set(r.TEMPLATES).union(
        *(m.TEMPLATES for m in mods), r.quality.TEMPLATES, r.research.TEMPLATES, r.legit.TEMPLATES
    )


def startup_check() -> None:
    """The presentation data, validated at the API's and the CLI's start: a broken file or an
    unknown screen, term or log template stops the program (sub-task 1)."""
    from simcore.kernel.errors import InvalidDataError

    problems = check_presentation(presentation(), known_templates())
    if problems:
        raise InvalidDataError("presentation data: " + "; ".join(problems))


# --- jobs -----------------------------------------------------------------------------------------


@dataclass
class _Job:
    id: int
    slug: str
    months: int
    month: int = 0
    seed: int | None = None
    status: Literal["running", "done", "failed"] = "running"
    code: str | None = None
    message: str | None = None
    done: threading.Event = field(default_factory=threading.Event)

    def out(self) -> JobOut:
        return JobOut(
            id=self.id,
            kind="start",
            status=self.status,
            month=self.month,
            months=self.months,
            seed=self.seed,
            slug=self.slug,
            code=self.code,
            message=self.message,
        )


_JOBS: dict[int, _Job] = {}
_JOBS_LOCK = threading.Lock()
_IDS = count(1)


def job(job_id: int) -> _Job:
    with _JOBS_LOCK:
        found = _JOBS.get(job_id)
    if found is None:
        raise JobNotFoundError(f"no job {job_id}")
    return found


def _run_start(j: _Job, body: StartGameIn, start_id: str) -> None:
    data = loader.game_data()
    start = presentation().start(start_id)
    assert start is not None

    def progress(month: int, months: int, seed: int) -> None:
        j.month, j.months, j.seed = month, months, seed

    try:
        built = starts.build(
            _folder(),
            body.slug,
            start,
            starts.NewGameArgs(
                body.org_name,
                body.leader_name,
                body.background,
                body.difficulty,
                body.ironman,
                body.leader_age,
            ),
            data,
            seed=body.seed,
            progress=progress,
        )
        record_new_game(saves.open_save(_folder(), built.slug), built.slug, body.guide)
        j.status = "done"
    except Exception as exc:  # the job reports every failure; nothing is left half-built
        from simcore.kernel.errors import SimError

        j.status = "failed"
        j.code = exc.code if isinstance(exc, SimError) else "build_failed"
        j.message = exc.message if isinstance(exc, SimError) else "the build failed"
        if not isinstance(exc, starts.StartNotReachedError):
            starts.remove_save(_folder(), body.slug)
    finally:
        j.done.set()


def start_job(body: StartGameIn) -> _Job:
    pres, data = presentation(), loader.game_data()
    start = pres.start(body.start)
    if start is None:
        raise UnknownStartError(f"unknown start {body.start!r}")
    path = saves.save_path(_folder(), body.slug)  # checks the name
    with _JOBS_LOCK:
        busy = any(j.slug == body.slug and j.status == "running" for j in _JOBS.values())
        if busy or path.exists():
            raise SaveExistsError(f"a save named {body.slug!r} already exists")
        j = _Job(next(_IDS), body.slug, starts.handover_turn(data, start))
        _JOBS[j.id] = j
    threading.Thread(target=_run_start, args=(j, body, start.id), daemon=True).start()
    return j


# --- routes ---------------------------------------------------------------------------------------


def register(errors: dict[int | str, dict[str, object]]) -> APIRouter:
    router = APIRouter()
    responses: dict[int | str, dict[str, object]] = dict(errors)

    @router.get(
        "/api/saves/{slug}/history/chronicle",
        response_model=ChronicleOut,
        responses=responses,
        operation_id="getChronicle",
    )
    def get_chronicle(
        slug: str, year: int | None = None, category: str | None = None, major: bool = False
    ) -> ChronicleOut:
        """The organisation's turning points, oldest first, from what is already logged."""
        path = saves.open_save(_folder(), slug)
        pres, data = presentation(), loader.game_data()
        rec = read_record(path, slug)
        every = history.chronicle(rec, pres, data)
        entries = history.filtered(every, year, category, major, rec)
        return ChronicleOut(
            categories=[CategoryOut(key=c.key, label=c.label) for c in pres.chronicle.categories],
            years=sorted({rec.year_of(e.turn) for e in every}),
            handover_turn=rec.start.handover_turn,
            before_handover_label=pres.chronicle.text.before_handover,
            entries=[entry_out(e, rec.year_of(e.turn)) for e in entries],
        )

    @router.get(
        "/api/saves/{slug}/downfall",
        response_model=DownfallOut,
        responses=responses,
        operation_id="getDownfall",
    )
    def get_downfall(slug: str) -> DownfallOut:
        """What brought us down: only once the game is over (409 `not_game_over` before)."""
        path = saves.open_save(_folder(), slug)
        rec = read_record(path, slug)
        d = history.downfall(rec, presentation(), loader.game_data())
        if d is None:
            raise NotGameOverError("the game is not over")
        return DownfallOut(
            title=d.title,
            end_turn=d.end_turn,
            end_label=d.end_label,
            end_line=d.end_line,
            chain_heading=d.chain_heading,
            chain=[entry_out(e, rec.year_of(e.turn)) for e in d.chain],
            peak_heading=d.peak_heading,
            peaks=[PeakOut(**vars_of(p)) for p in d.peaks],
            losses_heading=d.losses_heading,
            losses=[LossOut(reason=x.reason, count=x.count, line=x.line) for x in d.losses],
            curves_heading=d.curves_heading,
            curves=[CurvePointOut(**vars_of(c)) for c in d.curves],
        )

    @router.get(
        "/api/saves/{slug}/statistics",
        response_model=StatisticsOut,
        responses=responses,
        operation_id="getStatistics",
    )
    def get_statistics(
        slug: str, from_turn: int | None = None, to_turn: int | None = None
    ) -> StatisticsOut:
        """Every series over time, and a December comparison with each rival (shown values)."""
        path = saves.open_save(_folder(), slug)
        rec = read_record(path, slug)
        s = history.statistics(rec, loader.game_data(), from_turn, to_turn)
        return StatisticsOut(
            products=[ProductOut(key=k, name=n) for k, n in s.products],
            heat_bands=s.heat_bands,
            strength_bands=list(STRENGTH_BANDS),
            size_bands=list(MEMBERS_BANDS),
            handover_turn=rec.start.handover_turn,
            months=[
                MonthOut(
                    turn=m.turn,
                    date_label=m.date_label,
                    year=m.year,
                    before_handover=m.before_handover,
                    members=m.members,
                    stage=m.stage,
                    size_band=m.size_band,
                    plazas_held=m.plazas_held,
                    plazas_contested=m.plazas_contested,
                    heat_band=m.heat_band,
                    press_band=m.press_band,
                    dirty_cash_cents=m.dirty_cash_cents,
                    clean_cash_cents=m.clean_cash_cents,
                    plaza_tax_cents=m.plaza_tax_cents,
                    revenue=[
                        RevenueOut(product=k, cents=v) for k, v in sorted(m.revenue_cents.items())
                    ],
                )
                for m in s.months
            ],
            rivals=[
                RivalSeriesOut(
                    rival_id=r.rival_id,
                    name=r.name,
                    points=[RivalPointOut(**vars_of(p)) for p in r.points],
                )
                for r in s.rivals
            ],
            comparison=[
                CompareYearOut(
                    year=y.year,
                    turn=y.turn,
                    date_label=rec.date(y.turn),
                    plazas=y.plazas,
                    size_band=y.size_band,
                    rivals=[CompareRivalOut(**vars_of(r)) for r in y.rivals],
                )
                for y in s.comparison
            ],
        )

    @router.get("/api/profile", response_model=ProfileOut, operation_id="getProfile")
    def get_profile() -> ProfileOut:
        p = profile.load(_folder())
        return ProfileOut(
            name=p.name,
            earned=len(p.earned),
            total=len(presentation().achievements),
            unseen=sum(1 for e in p.earned.values() if not e.get("seen")),
            games_started=p.games_started,
        )

    @router.get(
        "/api/profile/achievements", response_model=AchievementsOut, operation_id="getAchievements"
    )
    def get_achievements() -> AchievementsOut:
        p = profile.load(_folder())
        return achievements_out(p)

    @router.post(
        "/api/profile/achievements/seen",
        response_model=AchievementsOut,
        operation_id="markAchievementsSeen",
    )
    def mark_seen(body: SeenIn) -> AchievementsOut:
        return achievements_out(profile.mark_seen(_folder(), body.keys))

    @router.get("/api/glossary", response_model=GlossaryOut, operation_id="getGlossary")
    def get_glossary() -> GlossaryOut:
        terms = sorted(presentation().glossary, key=lambda t: t.term.lower())
        return GlossaryOut(
            terms=[
                TermOut(
                    key=t.key,
                    term=t.term,
                    definition=t.definition,
                    screens=list(t.screens),
                    related=list(t.related),
                )
                for t in terms
            ]
        )

    @router.get("/api/help", response_model=HelpListOut, operation_id="getHelp")
    def get_help() -> HelpListOut:
        return HelpListOut(
            screens=[
                HelpOut(
                    key=h.key,
                    title=h.title,
                    path=h.path,
                    shows=h.shows,
                    decide=h.decide,
                    terms=list(h.terms),
                )
                for h in presentation().help
            ]
        )

    @router.get(
        "/api/saves/{slug}/guide",
        response_model=GuideOut,
        responses=responses,
        operation_id="getGuide",
    )
    def get_guide(slug: str) -> GuideOut:
        return _guide(slug)

    @router.put(
        "/api/saves/{slug}/guide",
        response_model=GuideOut,
        responses=responses,
        operation_id="putGuide",
    )
    def put_guide(slug: str, body: GuideIn) -> GuideOut:
        path = saves.open_save(_folder(), slug)
        token = saves.save_start(path).token
        guide_mod.change(
            _folder(),
            token,
            len(presentation().guide),
            guide_mod.GuideChange(body.on, body.done, body.skip, body.off_for_good, body.restart),
        )
        return _guide(slug)

    @router.get("/api/starts", response_model=StartsOut, operation_id="getStarts")
    def get_starts() -> StartsOut:
        pres = presentation()
        data = loader.game_data()
        first = data.scenarios.scenario(data.scenarios.default_scenario)
        assert first is not None
        from simcore.kernel.calendar import format_turn

        return StartsOut(
            standard=pres.starts.standard,
            starts=[
                StartOut(
                    id=s.id,
                    name=s.name,
                    description=s.description,
                    date_label=format_turn(starts.handover_turn(data, s), first.start_ym),
                    stage=s.stage,
                )
                for s in pres.starts.starts
            ],
            guide_default=profile.first_game(_folder()),
        )

    @router.post(
        "/api/saves/start",
        response_model=JobOut,
        status_code=202,
        responses=responses,
        operation_id="startGame",
    )
    def start_game(body: StartGameIn) -> JobOut:
        """Build a scenario start as a job: the builder plays from January 2006 to the
        handover month; poll `GET /api/jobs/{id}` for the month and then the save's slug."""
        return start_job(body).out()

    @router.get(
        "/api/jobs/{job_id}", response_model=JobOut, responses=responses, operation_id="getJob"
    )
    def get_job(job_id: int) -> JobOut:
        return job(job_id).out()

    return router


def vars_of(obj: object) -> dict[str, object]:
    """A slotted dataclass's fields as a dict (for the response models)."""
    from dataclasses import fields

    return {f.name: getattr(obj, f.name) for f in fields(obj)}  # type: ignore[arg-type]


def achievements_out(p: profile.Profile) -> AchievementsOut:
    rows: list[AchievementOut] = []
    for a in presentation().achievements:
        got = p.earned.get(a.key)
        shown = got is not None or not a.hidden
        rows.append(
            AchievementOut(
                key=a.key,
                title=a.title if shown else "???",
                description=a.description if shown else "???",
                secret=a.hidden,
                earned=got is not None,
                save=None if got is None else str(got.get("save")),
                date_label=None if got is None else str(got.get("date_label")),
                real_date=None if got is None else str(got.get("real_date")),
                start=None if got is None else str(got.get("start")),
                difficulty=None if got is None else str(got.get("difficulty")),
                seen=bool(got and got.get("seen")),
            )
        )
    return AchievementsOut(profile=p.name, achievements=rows)


def _guide(slug: str) -> GuideOut:
    path = saves.open_save(_folder(), slug, keep=False)
    prof = profile.load(_folder())
    eligible, on, skipped = guide_mod.status(prof, slug, saves.save_start(path).token)
    if not (eligible and on):  # no panel: answered from the profile alone, every screen asks
        return GuideOut(eligible=eligible, on=on, skipped=skipped, current=None, steps=[])
    saves.open_save(_folder(), slug)  # the panel shows: read the save in once, as other screens
    state = current_state(path)
    rec = read_record(path, slug, state)
    searches_open = any(s.status == "open" for s in state.sub(Recruitment).searches)
    v = guide_mod.view(rec, presentation(), prof, searches_open)
    return GuideOut(
        eligible=v.eligible,
        on=v.on,
        skipped=v.skipped,
        current=v.current,
        steps=[GuideStepOut(**vars_of(s)) for s in v.steps],
    )
