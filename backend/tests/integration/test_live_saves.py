"""PL-M3a.1: the open save and the writes of only what changed give exactly the saves the full
rewrite gave (tests/reference.py), month by month, through turns, actions, failures and
another connection's commits; and a quiet record costs nothing.

The suite runs with PLAZA_STATE_CACHE_CHECK=1 (tests/conftest.py), so every turn and action
that starts from a kept state is also compared with a cold read of the save."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest
from simcore.kernel.errors import SimError, UnknownPersonError
from simcore.state import CoreState

from plaza.db import live, rows, saves
from plaza.sim.actions import Action, Promote
from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.recruitment import Recruitment
from tests.load import month_actions, save_act, save_month, written_save
from tests.reference import dump, reference_action, reference_turn
from tests.support import make_save


def _reference_month(path: Path, data: GameData) -> None:
    def act(_state: CoreState, action: Action) -> CoreState:
        return reference_action(path, data, action).state

    state, _ = saves.read_state(path)
    month_actions(state, data, act)


def _pair(save_dir: Path, data: GameData, seed: int = 1) -> tuple[Path, Path]:
    return (
        make_save(save_dir, data, slug="live", seed=seed),
        make_save(save_dir, data, slug="reference", seed=seed),
    )


def _load_matches_the_full_rewrite(save_dir: Path, data: GameData, months: int) -> None:
    """Decision 18's load: recruitment, offers, crews and claims each month (actions
    interleaved with turns), then the turn; both saves' tables equal every month."""
    new, ref = _pair(save_dir, data)
    for month in range(months):
        save_month(new, data)
        _reference_month(ref, data)
        assert dump(new) == dump(ref), f"after the actions before month {month + 1}"
        saves.run_turn(new, data)
        reference_turn(ref, data)
        assert dump(new) == dump(ref), f"after month {month + 1}"
    state = saves.read_state(new)[0]
    assert len(state.sub(Members).people) > months  # the load was played, not skipped


def test_the_load_matches_the_full_rewrite_for_three_years(save_dir: Path, data: GameData) -> None:
    """In `check`: three years cover recruitment, offers, the first two crews and claims."""
    _load_matches_the_full_rewrite(save_dir, data, 36)


@pytest.mark.nightly
def test_the_load_matches_the_full_rewrite_for_ten_years(save_dir: Path, data: GameData) -> None:
    """The brief's 120 months (about ten minutes, so nightly; decision 4)."""
    _load_matches_the_full_rewrite(save_dir, data, 120)


def test_golden_seed_1_matches_the_full_rewrite_for_the_campaign(
    save_dir: Path, data: GameData
) -> None:
    new, ref = _pair(save_dir, data)
    for month in range(360):
        saves.run_turn(new, data)
        reference_turn(ref, data)
        assert dump(new) == dump(ref), f"after month {month + 1}"
    assert saves.read_state(new)[0].meta.status == "campaign_complete"


def _crash_after_writing(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    real = getattr(saves, name)

    def crash(*args: Any, **kwargs: Any) -> Any:
        real(*args, **kwargs)  # every row written, then the step fails
        raise RuntimeError("power cut")

    monkeypatch.setattr(saves, name, crash)


def test_a_failed_turn_then_played_again_matches_a_save_that_never_failed(
    save_dir: Path, data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    new, ref = _pair(save_dir, data)
    for _ in range(14):  # into the second year: a crew has formed
        save_month(new, data)
        saves.run_turn(new, data)
        _reference_month(ref, data)
        reference_turn(ref, data)
    save_month(new, data)
    _reference_month(ref, data)
    with monkeypatch.context() as m:
        _crash_after_writing(m, "write_turn")
        with pytest.raises(RuntimeError):
            saves.run_turn(new, data)
    assert live.recall(new) is None  # what was kept was dropped
    saves.run_turn(new, data)
    reference_turn(ref, data)
    assert dump(new) == dump(ref)


def test_a_failed_action_then_the_month_matches_a_save_that_never_failed(
    save_dir: Path, data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    new, ref = _pair(save_dir, data)
    for _ in range(3):
        saves.run_turn(new, data)
        reference_turn(ref, data)
    with monkeypatch.context() as m:
        _crash_after_writing(m, "sync")
        with pytest.raises(RuntimeError):
            save_month(new, data)  # the month's first action fails after writing its rows
    assert live.recall(new) is None
    save_month(new, data)
    saves.run_turn(new, data)
    _reference_month(ref, data)
    reference_turn(ref, data)
    assert dump(new) == dump(ref)


def test_a_refused_action_keeps_the_state_and_changes_nothing(
    save_dir: Path, data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PL-M19c: a refusal writes nothing, so the kept state stays, and the next action and
    month start from it without reading the save; the save equals one never refused."""
    monkeypatch.delenv(live.CHECK_ENV, raising=False)  # it reads the save on purpose
    new, ref = _pair(save_dir, data)
    for _ in range(3):
        saves.run_turn(new, data)
        reference_turn(ref, data)
    kept = live.recall(new)
    assert kept is not None
    before = dump(new)

    def cold(_session: Any) -> Any:
        raise AssertionError("the save was read again")

    with monkeypatch.context() as m:
        m.setattr(live, "read", cold)
        for _ in range(2):
            with pytest.raises(UnknownPersonError):
                saves.run_action(new, data, Promote(999))
            assert live.recall(new) is kept
        assert dump(new) == before
        saves.run_action(new, data, _an_action(ref, data))
        saves.run_turn(new, data)
    reference_action(ref, data, _an_action(ref, data))
    reference_turn(ref, data)
    assert dump(new) == dump(ref)


def test_an_error_that_is_not_a_refusal_drops_what_was_kept(
    save_dir: Path, data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A rule error once writing has begun, and any other error while applying, drop it."""
    path = make_save(save_dir, data, slug="live", seed=1)

    def fail(error: Exception) -> Any:
        def step(*_args: Any, **_kwargs: Any) -> Any:
            raise error

        return step

    for name, error in (("sync", SimError("late")), ("apply_action", RuntimeError("a bug"))):
        saves.run_turn(path, data)
        assert live.recall(path) is not None
        with monkeypatch.context() as m:
            m.setattr(saves, name, fail(error))
            with pytest.raises(type(error)):
                saves.run_action(path, data, _an_action(path, data))
        assert live.recall(path) is None


def test_another_connections_commit_is_read_not_overwritten(
    save_dir: Path, data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the check off, only the file's stamp can tell the kept state is stale."""
    monkeypatch.delenv(live.CHECK_ENV, raising=False)
    new, ref = _pair(save_dir, data)
    for path in (new, ref):
        reference_turn(path, data)
    saves.run_turn(new, data)  # kept: month 2
    assert live.recall(new) is not None
    reference_turn(new, data)  # another writer plays month 3
    assert live.recall(new) is None  # the stamp moved
    saves.run_turn(new, data)  # month 4, from the save
    save_act(new, data)(saves.read_state(new)[0], _an_action(new, data))
    reference_turn(new, data)  # another writer again, after an action
    saves.run_turn(new, data)
    for _ in range(3):
        reference_turn(ref, data)  # months 2-4
    reference_action(ref, data, _an_action(ref, data))
    for _ in range(2):
        reference_turn(ref, data)
    assert dump(new) == dump(ref)


def _an_action(path: Path, data: GameData) -> Action:
    from plaza.sim.actions import OpenSearch
    from plaza.sim.members import LEADER_ID

    return OpenSearch(LEADER_ID, "producing_region", "courier", "vouched")


def test_a_month_writes_only_the_rows_that_changed_and_encodes_no_quiet_record(
    save_dir: Path, data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    written_save(save_dir, data, "quiet", 100)
    path = saves.open_save(save_dir, "quiet")
    save_month(path, data)
    saves.run_turn(path, data)  # the first month after opening compares every record
    save_month(path, data)
    kept = live.recall(path)
    assert kept is not None
    before_state, before = kept.state, rows.stored_rows(kept.rows)

    encoded_people: list[int] = []
    people = rows.SECTIONS[0]
    assert people.name == "people"

    def counting(key: Any, record: Any) -> Any:
        encoded_people.append(record.id)
        return people.encode(key, record)

    monkeypatch.setattr(
        rows, "SECTIONS", (dataclasses.replace(people, encode=counting), *rows.SECTIONS[1:])
    )
    saves.run_turn(path, data)
    after_live = live.recall(path)
    assert after_live is not None and after_live.stats is not None
    after = rows.stored_rows(after_live.rows)

    # Exactly the differing rows were written, and the cache is what the save holds.
    differing = sum(
        sum(1 for k, r in after[t].items() if before[t].get(k) != r)
        + sum(1 for k in before[t] if k not in after[t])
        for t in after
    )
    st = after_live.stats
    assert st.inserted + st.updated + st.deleted == differing

    # Never-hired recruits whose records did not change were neither encoded nor written.
    members = before_state.sub(Members)
    hired = {e.person_id for e in members.employments}
    never_hired = {
        c.person_id
        for c in before_state.sub(Recruitment).candidates
        if c.status in ("declined", "expired") and c.person_id not in hired
    }
    assert len(never_hired) > 50
    written = {k[0] for k, r in after["person"].items() if before["person"].get(k) != r} | {
        k[0] for k, r in after["person_attribute"].items() if before["person_attribute"].get(k) != r
    }
    assert not never_hired & set(encoded_people)
    assert not never_hired & written
    assert len(encoded_people) <= len(members.active_ids(1)) + 10


LOGISTICS_TABLES = (
    "logistics_meta",
    "open_route",
    "consignment",
    "shipment_result",
    "market_stock",
)


def test_a_route_action_writes_its_route_row_alone(save_dir: Path, data: GameData) -> None:
    """PL-M3c: the logistics tables go through the row sync; setting one route's load
    rewrites that route's row and no other logistics row, and an action outside logistics
    writes none."""
    from plaza.sim.logistics_actions import SetRouteLoad
    from plaza.sim.org_actions import CreateUnit, RenameUnit

    path = make_save(save_dir, data, slug="routes", seed=1)
    for _ in range(3):
        saves.run_turn(path, data)
    saves.run_action(path, data, CreateUnit("crew", "Drivers"))  # compares every record once
    kept = live.recall(path)
    assert kept is not None
    before = rows.stored_rows(kept.rows)

    def changed(after: dict[str, dict[Any, Any]]) -> dict[str, int]:
        return {
            t: sum(1 for k, r in after[t].items() if before[t].get(k) != r)
            + sum(1 for k in before[t] if k not in after[t])
            for t in LOGISTICS_TABLES
        }

    saves.run_action(path, data, RenameUnit(1, "Couriers"))
    kept = live.recall(path)
    assert kept is not None
    assert set(changed(rows.stored_rows(kept.rows)).values()) == {0}

    before = rows.stored_rows(kept.rows)
    saves.run_action(path, data, SetRouteLoad(1, "cannabis", 5))
    kept = live.recall(path)
    assert kept is not None and kept.stats is not None
    assert changed(rows.stored_rows(kept.rows)) == {
        "logistics_meta": 0,
        "open_route": 1,
        "consignment": 0,
        "shipment_result": 0,
        "market_stock": 0,
    }
