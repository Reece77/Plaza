"""PL-M2 persistence: the structure and seats round-trip through schema v4, a player action
is one transaction (a refused one writes nothing), and the action log (PL-M1b's) replays the
save."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from simcore.kernel.errors import OrgRuleError
from simcore.org.models import OrgState
from simcore.org.seat_models import LeadershipState
from simcore.state import encode_state, sub_digests
from sqlalchemy import select

from plaza.db import saves
from plaza.db.models import ActionLogRow
from plaza.sim.data_models import GameData
from plaza.sim.org_actions import (
    REGISTRY,
    AppointSeat,
    CreateUnit,
    MoveMember,
    OrgAction,
    SetAuthority,
    SetUnitLeader,
    apply_action,
)
from tests.support import make_save, play_from, started


def action_log(path: Path) -> list[tuple[int, int, dict[str, object]]]:
    """(turn, seq, payload with its kind) of every logged action, in order."""
    with saves._sessions(path)() as session:
        rows = session.scalars(select(ActionLogRow).order_by(ActionLogRow.seq))
        return [(r.turn, r.seq, {**json.loads(r.payload_json), "kind": r.kind}) for r in rows]


ACTIONS: tuple[OrgAction, ...] = (
    CreateUnit("crew", "Crew A"),
    CreateUnit("crew", "Crew B"),
    MoveMember(3, 1),
    MoveMember(5, 1),
    SetUnitLeader(1, 3),
    MoveMember(6, 2),
    MoveMember(8, 2),
    AppointSeat("second_in_command", 2),
    SetAuthority("second_in_command", True),
    AppointSeat("head_of_security", 8),
)


def test_structure_round_trips_and_the_log_replays(save_dir: Path, data: GameData) -> None:
    path = make_save(save_dir, data, slug="org", seed=7)
    for action in ACTIONS:
        saves.run_action(path, data, action)
    for _ in range(3):
        saves.run_turn(path, data)
    state, _ = saves.read_state(path)
    org = state.sub(OrgState)
    assert org.unit(2).leader_id in (6, 8)  # type: ignore[union-attr]  # the 2IC acted
    assert len(state.sub(LeadershipState).decisions) == 1
    assert org.nudges == ()  # cleared each month until morale exists

    logged = action_log(path)
    assert [(t, s) for t, s, _ in logged] == [(0, n) for n in range(1, len(ACTIONS) + 1)]
    replayed = started(data, seed=7)
    for _turn, _seq, payload in logged:
        replayed = apply_action(replayed, REGISTRY.from_payload(payload), data)
    replayed = play_from(replayed, data, 3)
    assert sub_digests(replayed) == sub_digests(state)  # the saves differ only in name


def test_a_refused_action_writes_nothing(save_dir: Path, data: GameData) -> None:
    path = make_save(save_dir, data, slug="no", seed=7)
    before = encode_state(saves.read_state(path)[0])
    with pytest.raises(OrgRuleError):
        saves.run_action(path, data, CreateUnit("cell", "Too soon"))
    assert encode_state(saves.read_state(path)[0]) == before
    assert action_log(path) == []


def test_a_save_without_actions_has_an_empty_structure(save_dir: Path, data: GameData) -> None:
    path = make_save(save_dir, data, slug="empty", seed=7)
    saves.run_turn(path, data)
    state, _ = saves.read_state(path)
    assert state.sub(OrgState).units == () and state.sub(LeadershipState).holders == ()
