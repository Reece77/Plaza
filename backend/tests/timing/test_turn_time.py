"""Turn time (PL-M3a.1; Partner Track's T12 pattern): decision 18's load (tests/load.py) on
`SEED`, its player keeping a successor (PL-M20), through the save, at the player's fsync setting and
without the suite's state check.

- `make check-timing` (alone, after the parallel suite): the campaign is played in the pure
  sim to December 2034 and written into a save; year 30 (turns 348-359) is then played through
  `run_turn` three times from copies of that file. Each month reads the fastest of its three
  runs, and every month must be under 500 ms (Reece, 2026-12-03, question 1).
- nightly: 360 months through the save in one process; the mean turn must be under 250 ms
  and year 30's slowest under 500 ms (question 3).
"""

from __future__ import annotations

import shutil
import statistics
import time
from pathlib import Path

import pytest
from simcore_llm.offline import TemplateAdapter
from simcore_llm.settings import LLMSettings

from plaza.db import live, saves
from plaza.events.service import Meter, write_month
from plaza.sim.data_models import GameData
from plaza.sim.influence_state import Influence  # PL-M16
from tests.load import campaign_reading, reading_table, save_month, written_save

YEAR_30_BUDGET_S = 0.5  # tunable-exempt: the gate, no year-30 month at or over 500 ms
CAMPAIGN_MEAN_BUDGET_S = 0.25  # tunable-exempt: the nightly, the 360-month mean under 250 ms
RUNS = 3  # tunable-exempt: replays of year 30; each month reads its fastest (question 1)
YEAR_30 = 348  # tunable-exempt: January 2035, the campaign's 30th year
# PL-M10: seed 9, which plays all 360 months under the load at PL-M10's close. Seed 1's campaign
# ended on turn 202 after phase 1's agency (the leader convicted with no successor), so phase 2
# moved it to seed 2, which ends on turn 107 after phase 3; of seeds 1-5 and 8-10 only 9 plays on.
# PL-M13: the history to 2025 ends seed 9's load on turn 295 (the leader captured, no
# successor); with none of the agency's 2017-2025 answers and no generated years it still ends
# on turn 307, so it is the demand history, not a response's size. Of seeds 6, 7 and 11-16 only
# 7 and 12 play all 360 months; the gate moves to the lowest (brief note; Decisions made).
# PL-M20: stronger informants ended the load on all but one of seeds 1-60, so (Reece, 2026-12-30)
# its player keeps a successor (tests/load.py, `succession`): seeds 1-10 then all play 360 months.
# Seed 9 has the most members in year 30 of the ten, so the most to time.
SEED = 9  # tunable-exempt
RIVALS_UNGATED_FROM = 240  # tunable-exempt: January 2026, PL-M11's research timing gate
REGIONS_ENTERED_ON = 240  # tunable-exempt: January 2026, PL-M14's corridors timing gate
# PL-M14b: with all six other regions, the export markets and the CNO live from January 2026.
# PL-M20: with a successor nine of seeds 1-10 play 360 months this way; seed 9 is again the largest.
REGIONS_SEED = 9  # tunable-exempt
TEMPLATES = Meter(LLMSettings(adapter="templates"))  # PL-M8: the default adapter, no meter file


@pytest.fixture
def player_save_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """A player's save: fsync on (NORMAL), and no cold re-read to check the kept state."""
    monkeypatch.setenv("PLAZA_SQLITE_SYNC", "NORMAL")
    monkeypatch.delenv(live.CHECK_ENV, raising=False)


@pytest.fixture(scope="module")
def played_29_years(tmp_path_factory: pytest.TempPathFactory, data: GameData) -> Path:
    """The load played to December 2034, once: the tests that start from the same 29 years
    (the plain load, everything automated, reach everywhere) each time their own copy."""
    return written_save(
        tmp_path_factory.mktemp("year29"), data, "year29", YEAR_30, succession=True, seed=SEED
    )


@pytest.fixture
def year_29(played_29_years: Path, save_dir: Path) -> Path:
    """This test's own copy of the 29-year save, in its own save folder."""
    save_dir.mkdir(parents=True, exist_ok=True)
    target = saves.save_path(save_dir, "year29")
    shutil.copyfile(played_29_years, target)
    return target


def _copy(source: Path, slug: str) -> Path:
    target = saves.save_path(source.parent, slug)
    shutil.copyfile(source, target)  # the writer's connection is closed: no WAL to copy
    return target


@pytest.mark.timing
def test_year_30_turns_stay_under_500_ms(
    save_dir: Path, data: GameData, player_save_settings: None, year_29: Path
) -> None:
    source = year_29
    runs: list[list[float]] = []
    for run in range(RUNS):
        _copy(source, f"run{run}")
        path = saves.open_save(save_dir, f"run{run}")  # read once, at open
        times = []
        for _ in range(12):
            save_month(path, data, True)
            start = time.perf_counter()
            saves.run_turn(path, data)
            write_month(path, data, TemplateAdapter(), TEMPLATES)  # PL-M8: the event service
            times.append(time.perf_counter() - start)
        runs.append(times)
    fastest = [min(month) for month in zip(*runs, strict=True)]
    print(
        f"\nyear 30 (fastest of {RUNS} a month): "
        + ", ".join(f"{t * 1000:.0f}" for t in fastest)
        + f" ms; mean {statistics.mean(fastest) * 1000:.0f} ms, max {max(fastest) * 1000:.0f} ms"
    )
    assert max(fastest) < YEAR_30_BUDGET_S


@pytest.mark.timing
def test_year_30_turns_stay_under_500_ms_with_everything_automated(
    save_dir: Path, data: GameData, player_save_settings: None, year_29: Path
) -> None:
    """PL-M17: the same load, every seat filled and every area automated at the end of year
    29 (brief sub-task 15), then year 30 timed as above."""
    from plaza.sim.automation.actions import AutomateAll
    from plaza.sim.automation.state import Automation
    from tests.practice import AUTO_SEATS

    source = year_29
    runs: list[list[float]] = []
    automated: list[str] = []
    for run in range(RUNS):
        _copy(source, f"auto{run}")  # the untouched year-29 save; automated on the copy
        copy = saves.open_save(save_dir, f"auto{run}")
        _fill_seats(copy, data, AUTO_SEATS)
        saves.run_action(copy, data, AutomateAll())
        state, _ = saves.read_state(copy)
        automated = [a.key for a in state.sub(Automation).areas if a.automated]
        assert len(automated) >= 4, automated
        times = []
        for _ in range(12):
            save_month(copy, data, True)
            start = time.perf_counter()
            saves.run_turn(copy, data)
            write_month(copy, data, TemplateAdapter(), TEMPLATES)
            times.append(time.perf_counter() - start)
        runs.append(times)
    fastest = [min(month) for month in zip(*runs, strict=True)]
    print(
        f"\nyear 30, {len(automated)} areas automated (fastest of {RUNS} a month): "
        + ", ".join(f"{t * 1000:.0f}" for t in fastest)
        + f" ms; mean {statistics.mean(fastest) * 1000:.0f} ms, max {max(fastest) * 1000:.0f} ms"
    )
    assert max(fastest) < YEAR_30_BUDGET_S


@pytest.mark.timing
def test_year_30_turns_stay_under_500_ms_with_research(
    save_dir: Path, data: GameData, player_save_settings: None
) -> None:
    """PL-M11 (T-M11-4): the same load with rivals researching as far as their cash allows and
    the player running a project in every branch it can from the end of year 29 (brief
    sub-task 11): the cheapest node it may start, the idle member of best shown skill
    researching. Rivals research only with twelve months of their costs in cash, which few
    hold, so the worst case lifts that gate from January 2026 (`rival_research_ungated`): a
    rival then starts a project each December unless its cash is below zero. Lifted from 2006,
    the load ends before year 30 on seeds 1-13; from 2026 seed 7 completes the campaign. Its
    other rivals' cash is below zero, so they cannot research (brief, Decisions made)."""
    from plaza.sim.research.state import Research
    from plaza.sim.rivals_state import Rivals
    from plaza.sim.state import PLAYER_ORG_ID
    from tests.support import rival_research_ungated

    ungated = rival_research_ungated(data)
    source = written_save(
        save_dir,
        data,
        "research29",
        YEAR_30,
        succession=True,
        seed=SEED,
        switch=(RIVALS_UNGATED_FROM, ungated),
    )
    data = ungated  # year 30 too
    runs: list[list[float]] = []
    started, nodes = 0, []
    for run in range(RUNS):
        _copy(source, f"research{run}")
        copy = saves.open_save(save_dir, f"research{run}")
        _start_research(copy, data)
        state, _ = saves.read_state(copy)
        started = len(state.sub(Research).projects_of(PLAYER_ORG_ID))
        assert started >= 4, started
        research = state.sub(Research)
        live = [rv.id for rv in state.sub(Rivals).active()]
        nodes = [len(research.known_of(rid, rival=True)) for rid in live]
        assert any(nodes) and research.rival_projects, nodes
        times = []
        for _ in range(12):
            save_month(copy, data, True)
            start = time.perf_counter()
            saves.run_turn(copy, data)
            write_month(copy, data, TemplateAdapter(), TEMPLATES)
            times.append(time.perf_counter() - start)
        runs.append(times)
    fastest = [min(month) for month in zip(*runs, strict=True)]
    print(
        f"\nyear 30, {started} projects, rivals' nodes {nodes} (fastest of {RUNS} a month): "
        + ", ".join(f"{t * 1000:.0f}" for t in fastest)
        + f" ms; mean {statistics.mean(fastest) * 1000:.0f} ms, max {max(fastest) * 1000:.0f} ms"
    )
    assert max(fastest) < YEAR_30_BUDGET_S


@pytest.mark.timing
def test_year_30_turns_stay_under_500_ms_with_every_corridor_live(
    save_dir: Path, data: GameData, player_save_settings: None
) -> None:
    """PL-M14 (Reece's gate): the same load with every region entered in January 2026, so all
    56 plazas and their organisations, the four markets and Europe's agency (PL-M14b) have been
    live for nine years when year 30 is timed."""
    from plaza.sim.abroad_state import Abroad
    from plaza.sim.corridors_state import Corridors
    from plaza.sim.rivals_state import Rivals

    source = written_save(
        save_dir,
        data,
        "regions29",
        YEAR_30,
        succession=True,
        seed=REGIONS_SEED,
        enter_all=REGIONS_ENTERED_ON,
    )
    runs: list[list[float]] = []
    rivals = 0
    for run in range(RUNS):
        _copy(source, f"regions{run}")
        copy = saves.open_save(save_dir, f"regions{run}")
        state, _ = saves.read_state(copy)
        assert not state.sub(Corridors).flows and state.meta.status == "active"
        assert state.sub(Abroad).opened_ids() == {2, 3, 4} and state.sub(Abroad).agency
        rivals = len(state.sub(Rivals).active())
        times = []
        for _ in range(12):
            save_month(copy, data, True)
            start = time.perf_counter()
            saves.run_turn(copy, data)
            write_month(copy, data, TemplateAdapter(), TEMPLATES)
            times.append(time.perf_counter() - start)
        runs.append(times)
    fastest = [min(month) for month in zip(*runs, strict=True)]
    print(
        f"\nyear 30, every region live, {rivals} rivals (fastest of {RUNS} a month): "
        + ", ".join(f"{t * 1000:.0f}" for t in fastest)
        + f" ms; mean {statistics.mean(fastest) * 1000:.0f} ms, max {max(fastest) * 1000:.0f} ms"
    )
    assert max(fastest) < YEAR_30_BUDGET_S


def _start_research(path: Path, data: GameData) -> None:
    """A project in each branch the player can start one in: its cheapest node, with the idle
    member whose shown skill in the branch is best."""
    from simcore.kernel.errors import SimError

    from plaza.sim.research.actions import StartResearch
    from plaza.sim.research.projects import can_start
    from plaza.sim.research.views import research_view
    from plaza.sim.state import PLAYER_ORG_ID

    state, _ = saves.read_state(path)
    for branch in data.research.branches:
        nodes = [
            n
            for n in data.research.of_branch(branch.key)
            if n.researchable and can_start(state, data, PLAYER_ORG_ID, n).ok
        ]
        if not nodes:
            continue
        node = min(nodes, key=lambda n: (n.project_cost()[0], n.id))
        idle = [
            (max((s.lo + s.hi) / 2 for s in m.skills if s.branch == branch.key), -m.id, m.id)
            for m in research_view(state, data).members
            if m.researching is None
        ]
        pick = max(idle, default=None)
        action = StartResearch(node.key, None if pick is None else pick[2])
        try:
            state = saves.run_action(path, data, action).state
        except SimError:  # the researcher refused (the game's rule): start it unstaffed
            state = saves.run_action(path, data, StartResearch(node.key, None)).state


def _fill_seats(path: Path, data: GameData, seats: tuple[str, ...]) -> None:
    """Each empty seat filled with the first member the game accepts for it. PL-M10c: each
    candidate is screened with the rule itself (`appoint_seat`, pure, no draw) on the state
    already read, and only the accepted appointment goes through the save; a refusal through
    the save re-read the whole save, so the setup's time grew with the refusals."""
    from simcore.kernel.errors import SimError

    from plaza.sim.automation import owners as own
    from plaza.sim.members import Members
    from plaza.sim.org_actions import AppointSeat, appoint_seat
    from plaza.sim.state import PLAYER_ORG_ID
    from plaza.sim.structure import root_leader

    state, _ = saves.read_state(path)
    staff = state.sub(Members).active_ids(PLAYER_ORG_ID)
    held = {own.seat_of(state, pid) for pid in staff}
    seated = {pid for pid in staff if own.seat_of(state, pid) is not None}
    for seat in seats:
        if seat in held:
            continue
        for pid in staff:
            if pid in seated or pid == root_leader(state):
                continue
            try:
                appoint_seat(state, AppointSeat(seat, pid), data)
                state = saves.run_action(path, data, AppointSeat(seat, pid)).state
            except SimError:
                continue
            seated.add(pid)
            break


@pytest.mark.nightly
@pytest.mark.timing
def test_the_campaign_averages_under_250_ms(
    save_dir: Path, data: GameData, player_save_settings: None
) -> None:
    from tests.support import make_save

    # PL-M20 (question 11, approved by Reece): each month of year 30 is the fastest of three
    # plays, as `check-timing` reads it, so one stall of a shared runner is no miss.
    path = make_save(save_dir, data, slug="campaign", seed=SEED)
    times = campaign_reading(path, data, turns=YEAR_30, succession=True)
    plays = []
    for run in range(RUNS):
        _copy(path, f"campaign{run}")
        copy = saves.open_save(save_dir, f"campaign{run}")
        assert saves.read_state(copy)[0].turn == YEAR_30  # the copy holds every month played
        plays.append(campaign_reading(copy, data, turns=12, succession=True))
    times += [min(month) for month in zip(*plays, strict=True)]
    print("\n" + reading_table(times))
    assert statistics.mean(times) < CAMPAIGN_MEAN_BUDGET_S
    assert max(times[YEAR_30:]) < YEAR_30_BUDGET_S


@pytest.mark.timing
def test_year_30_turns_stay_under_500_ms_with_reach_everywhere(
    save_dir: Path, data: GameData, player_save_settings: None, year_29: Path
) -> None:
    """PL-M16: the same load with reach set to the top level on every line the organisation may
    buy at the end of year 29 (brief sub-task 11), then year 30 timed as above. The load cannot
    pay for every line, so each is set at its target's points (as the e2e fixture sets its
    lines): every line then draws each month while it decays, and the relief is read by every
    odds it lowers."""
    from plaza.sim.influence import eligible_plazas, institutions_at, plaza_of
    from plaza.sim.influence_actions import SetReach, check_reach

    source = year_29
    top = data.balance.influence.max_level
    runs: list[list[float]] = []
    lines = held = left = 0
    for run in range(RUNS):
        _copy(source, f"reach{run}")
        copy = saves.open_save(save_dir, f"reach{run}")
        state, _ = saves.read_state(copy)
        for pid in sorted(eligible_plazas(state, data)):
            plaza = plaza_of(data, pid)
            for institution in institutions_at(data, plaza) if plaza is not None else ():
                action = SetReach(pid, institution, top)
                check_reach(state, action, data)  # pure: the rule, before the save's write
                saves.run_action(copy, data, action)
        start_reach = saves.update_state(
            copy, lambda _s, st: st.with_sub(_at_target(st.sub(Influence), data))
        ).sub(Influence)
        lines = len(start_reach.lines)
        held = sum(1 for ln in start_reach.lines if ln.points > 0)
        times = []
        for _ in range(12):
            save_month(copy, data, True)
            start = time.perf_counter()
            saves.run_turn(copy, data)
            write_month(copy, data, TemplateAdapter(), TEMPLATES)
            times.append(time.perf_counter() - start)
        runs.append(times)
        left = sum(1 for ln in saves.read_state(copy)[0].sub(Influence).lines if ln.points > 0)
    assert lines > 0
    fastest = [min(month) for month in zip(*runs, strict=True)]
    print(
        f"\nyear 30, {lines} lines of reach, {held} with points at the start and {left} at the end"
        f" (fastest of {RUNS} a month): "
        + ", ".join(f"{t * 1000:.0f}" for t in fastest)
        + f" ms; mean {statistics.mean(fastest) * 1000:.0f} ms, max {max(fastest) * 1000:.0f} ms"
    )
    assert max(fastest) < YEAR_30_BUDGET_S


def _at_target(reach: Influence, data: GameData) -> Influence:
    """PL-M16: every line at its target's points (the timing test's setup, not a rule)."""
    import dataclasses

    per = data.balance.influence.points_per_level
    for line in reach.lines:
        reach = reach.put(dataclasses.replace(line, points=line.target * per))
    return reach


@pytest.mark.timing
def test_year_30_turns_stay_under_500_ms_with_every_era_live(
    save_dir: Path, data: GameData, player_save_settings: None
) -> None:
    """PL-M12: the same load with every rival that makes a synthetic racing (the monthly chance
    at one from January 2026, so each starts whatever it can pay for; at one from 2017 the load
    ends in 2032 on this seed, as PL-M11's gate did when lifted from the start), the player
    through every family a control has prompted by the end of year 29, and every control since
    2017 in force. Each month then reads every node's terms, each rival's squeeze and lead,
    and the calendar."""
    from plaza.sim.precursors.timeline import era_now
    from plaza.sim.research.state import Known, Research
    from plaza.sim.state import PLAYER_ORG_ID
    from tests.support import with_eras

    sure = with_eras(data, rival_start_bp=10_000)
    source = written_save(
        save_dir,
        data,
        "eras29",
        YEAR_30,
        succession=True,
        seed=SEED,
        switch=(RIVALS_UNGATED_FROM, sure),
    )
    data = sure
    runs: list[list[float]] = []
    prompted: list[str] = []
    rivals_through = 0
    for run in range(RUNS):
        _copy(source, f"eras{run}")
        copy = saves.open_save(save_dir, f"eras{run}")
        state, _ = saves.read_state(copy)
        now = era_now(state, data)
        prompted = [k for k in now.line.windows if now.line.announced(k, now.ym)]
        research = state.sub(Research)
        rivals_through = len(research.rival_known)
        for key in prompted:
            node = data.research.founding_family(key)
            assert node is not None
            research = research.with_known(Known(PLAYER_ORG_ID, node.key, state.turn - 1), False)
        saves.update_state(copy, lambda _s, st, r=research: st.with_sub(r))  # type: ignore[misc]
        times = []
        for _ in range(12):
            save_month(copy, data, True)
            start = time.perf_counter()
            saves.run_turn(copy, data)
            write_month(copy, data, TemplateAdapter(), TEMPLATES)
            times.append(time.perf_counter() - start)
        runs.append(times)
    assert len(prompted) >= 6 and rivals_through > 0  # the six dated families at least
    fastest = [min(month) for month in zip(*runs, strict=True)]
    print(
        f"\nyear 30, {len(prompted)} substitution families prompted, {rivals_through} rows of"
        f" rivals' research (fastest of {RUNS} a month): "
        + ", ".join(f"{t * 1000:.0f}" for t in fastest)
        + f" ms; mean {statistics.mean(fastest) * 1000:.0f} ms, max {max(fastest) * 1000:.0f} ms"
    )
    assert max(fastest) < YEAR_30_BUDGET_S
