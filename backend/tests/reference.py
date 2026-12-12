"""The persistence reference for PL-M3a.1: a turn and an action as PL-M3a played them (read
the whole save, play, rewrite every current-state row), and a dump of a save's tables to
compare with. Nothing is kept between calls, so these never touch `plaza.db.live`."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from simcore.turn import TurnResult
from simcore_db.turns import run_in_transaction
from sqlalchemy import select
from sqlalchemy.orm import Session

from plaza.db import saves
from plaza.db.models import Base
from plaza.db.presentation_io import write_rival_shown
from plaza.db.recruitment_io import append_action, next_seq
from plaza.db.state_io import (
    ledger_balances,
    load_state,
    write_entries,
    write_log,
    write_people,
    write_turn_full,
)
from plaza.sim.actions import Action, ActionResult, apply_action
from plaza.sim.books import cash
from plaza.sim.data_models import GameData
from plaza.sim.decisions import Decisions
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.turn import advance_turn


def reference_turn(path: Path, data: GameData) -> TurnResult:
    def persist(session: Session) -> TurnResult:
        state = load_state(session)
        result = advance_turn(
            state, Decisions(), rng_factory(state.meta.master_seed), data, ledger_balances(session)
        )
        write_turn_full(
            session, result.new_state, result.ledger_entries, result.log_items, result.snapshot
        )
        write_rival_shown(session, result.new_state, data)  # PL-M9d: as `saves.run_turn`
        return result

    return run_in_transaction(saves._sessions(path), persist)


def reference_action(path: Path, data: GameData, action: Action) -> ActionResult:
    def persist(session: Session) -> ActionResult:
        state = load_state(session)
        seq = next_seq(session)
        balances = ledger_balances(session)
        dirty_cash, _clean = cash(balances, PLAYER_ORG_ID)
        out = apply_action(
            state,
            action,
            data,
            rng_factory(state.meta.master_seed),
            seq,
            dirty_cash,
            balances=balances,
        )
        write_entries(session, out.entries)
        write_people(session, out.state)
        write_log(session, out.log)
        payload = {k: v for k, v in asdict(action).items() if k != "kind"}
        append_action(session, seq, state.turn, action.kind, payload)
        return out

    return run_in_transaction(saves._sessions(path), persist)


def dump(path: Path) -> dict[str, list[tuple[Any, ...]]]:
    """Every table of the save, rows sorted (row order on disk is not part of the content).
    The save's own name (its slug) and its file's token (PL-M9d's `save_start.token`, a random
    identity for the profile) are left out, so two saves can be compared."""
    with saves.session_for(path) as session:
        out = {
            t.name: sorted((tuple(r) for r in session.execute(select(t))), key=repr)
            for t in Base.metadata.sorted_tables
        }
    out["save_meta"] = [(r[0], None, *r[2:]) for r in out["save_meta"]]
    token = [c.name for c in Base.metadata.tables["save_start"].columns].index("token")
    out["save_start"] = [(*r[:token], None, *r[token + 1 :]) for r in out["save_start"]]
    return out
