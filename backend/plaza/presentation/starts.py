"""Scenario starts (PL-M9d sub-task 9): a standard new game played by a builder through the
ordinary save path (`saves.create_save`, `saves.run_action`, `saves.run_turn`, one transaction
a month) to the start's handover month, where the player takes over. No game code changes, and
every number reconciles: the save is an ordinary game with its whole history.

The builder's moves are copied from Partner Track-style reference players in this repository at
`dd9abc6`, which PL-M9c is rebuilding (so they are copied here, never imported):
- `backend/tests/load.py`: `_recruit`, `_claim_target`, `_crew` (recruit to a headcount; each
  January from the second year, a crew of six claims the lowest-id free plaza next to one held);
- `backend/tests/logistics_reference.py`: `START` (the second site, the lab, their crews, three
  more routes and their loads);
- `backend/tests/practice.py`: `open_cell` (a cell once cells unlock) and `lieutenant` (a member
  promoted to holder rank, a successor).
Changed: the headcount is the start's `recruit_to`, recruited through three open searches (one
search reaches about 44 members by 2013, short of stage 3); the lieutenant is named once stage 2
is reached; refusals by the game's rules are skipped. Every event is left to the answers phase,
which takes the first, most cautious choice (PL-M8 decision 3). The builder reads what the
screens show (counts, ids, ranks, recruits' asks) and never a hidden field.

A start whose position is not reached on the seed asked for (the stage missed, the game over,
the leader in custody or deposed at the handover) is tried again on derived seeds; the seed used
is recorded in `save_start`.
"""

from __future__ import annotations

import math
import secrets
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from simcore.kernel.errors import SimError
from simcore.kernel.rng import MAX_SEED
from simcore.org.models import OrgState
from simcore.state import CoreState
from simcore_db import backup
from simcore_llm.settings import LLMSettings, active_adapter

from plaza.db import live, saves
from plaza.db.presentation_io import SaveStart, new_token
from plaza.events.service import Meter, write_month
from plaza.presentation.data import Start
from plaza.sim.actions import Action, MakeOffer, Meet, OpenSearch, Promote
from plaza.sim.agency_views import cases_summary
from plaza.sim.council import rank_at_least
from plaza.sim.council_state import LEADER, Council
from plaza.sim.data_models import GameData
from plaza.sim.logistics import stage
from plaza.sim.logistics_actions import OpenRouteAction, SetRouteCash, SetRouteLoad
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.recruitment import Recruitment
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID, is_active
from plaza.sim.structure import player_person
from plaza.sim.supply_actions import AssignSiteCrew, OpenSite
from plaza.sim.territory import neighbour_ids
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory

CREW: Final = 6  # tunable-exempt: the builder's January crew (tests/load.py's CREW)
FIRST_CREW_TURN: Final = 12  # tunable-exempt: January of the second year (tests/load.py)
SEARCHES: Final = 3  # tunable-exempt: searches the builder keeps open (one per sponsor)
CELL_NAME: Final = "Cell 1"  # tunable-exempt: the builder's first cell (tests/practice.py)
CELL_MEMBERS: Final = 3  # tunable-exempt: members moved into it (tests/practice.py)
HOME: Final = 4  # tunable-exempt: the start plaza's id (tests/logistics_reference.py)
SHARE: Final = 10  # tunable-exempt: lots of a product on each truck route (the same file)
START_MOVES: Final[tuple[Action, ...]] = (  # tests/logistics_reference.py's START, unchanged
    OpenSite(HOME, "field", "makeshift", "cannabis", "greenhouse_cultivation"),
    OpenSite(HOME, "small_lab", "small_lab", "methamphetamine", "ephedrine_era"),
    CreateUnit("crew", "Growers"),
    CreateUnit("crew", "Lab"),
    MoveMember(8, 1),
    MoveMember(9, 1),
    MoveMember(3, 2),
    MoveMember(4, 2),
    AssignSiteCrew(2, 1),
    AssignSiteCrew(3, 2),
    OpenRouteAction(3),
    OpenRouteAction(5),
    OpenRouteAction(8),
    SetRouteCash(3, False),
    SetRouteCash(5, False),
    *(SetRouteLoad(r, p, SHARE) for r in (1, 3, 5) for p in ("cannabis", "methamphetamine")),
)

type Progress = Callable[[int, int, int], None]  # (month played, months to play, seed)


class StartNotReachedError(SimError):
    """No seed tried reached the start's position."""

    code = "start_not_reached"


@dataclass(frozen=True, slots=True)
class Built:
    slug: str
    seed_used: int
    seeds_tried: tuple[int, ...]
    handover_turn: int
    token: str


@dataclass(frozen=True, slots=True)
class NewGameArgs:
    org_name: str
    leader_name: str
    background: str
    difficulty: str | None = None
    ironman: bool = False
    leader_age: int | None = None


class Builder:
    """Plays one save to the handover month, through the save path."""

    def __init__(self, path: Path, data: GameData, start: Start) -> None:
        self.path, self.data, self.start = path, data, start
        self.state, _ = saves.read_state(path)
        self.meter = Meter(LLMSettings(adapter="templates"))
        self.adapter = active_adapter(LLMSettings(adapter="templates"), None, "templates")

    def act(self, action: Action) -> bool:
        """Apply `action`; a refusal by the game's rules is skipped. True when applied."""
        try:
            self.state = saves.run_action(self.path, self.data, action).state
        except SimError:
            return False
        return True

    # --- moves -----------------------------------------------------------------------------

    def _home_zone(self) -> str:
        home = self.state.sub(Territory).home_plaza_id
        return next(p.zone for p in self.data.plazas.plazas if p.id == home)

    def recruit(self) -> None:
        rec, members = self.state.sub(Recruitment), self.state.sub(Members)
        count = len(members.active_ids(PLAYER_ORG_ID))
        sponsors = {s.actor_id for s in rec.searches if s.status == "open"}
        for pid in sorted(members.active_ids(PLAYER_ORG_ID)):
            if len(sponsors) >= SEARCHES:
                break
            if pid not in sponsors and self.act(
                OpenSearch(pid, self._home_zone(), "courier", "vouched")
            ):
                sponsors.add(pid)
        rec = self.state.sub(Recruitment)
        pending = {o.candidate_id for o in rec.offers if o.status == "pending"}
        for c in rec.candidates:
            if c.status != "open" or c.person_id in pending:
                continue
            if count + len(pending) >= self.start.recruit_to:
                break
            salary = math.ceil(c.ask_cents / 12)
            if c.interviewed_turn is None:
                self.act(Meet(c.person_id))
            before = len(self.state.sub(Recruitment).offers)
            self.act(MakeOffer(c.person_id, salary))
            if len(self.state.sub(Recruitment).offers) > before:
                pending.add(c.person_id)

    def _claim_target(self) -> int | None:
        terr = self.state.sub(Territory)
        taken = {h.plaza_id for h in terr.holds}
        taken |= {h.plaza_id for r in self.state.sub(Rivals).active() for h in r.holdings}
        near = {n for p in terr.held_ids() for n in neighbour_ids(self.data, p)}
        free = sorted(near - taken)
        return free[0] if free else None

    def _root(self) -> list[int]:
        in_unit = {m.person_id for m in self.state.sub(OrgState).members}
        me = player_person(self.state)
        return [
            pid
            for pid in self.state.sub(Members).active_ids(PLAYER_ORG_ID)
            if pid not in (LEADER_ID, me) and pid not in in_unit
        ]

    def crew(self) -> None:
        root = self._root()
        if len(root) < CREW:
            return
        target = self._claim_target()
        if target is None:
            return
        unit_id = self.state.sub(OrgState).next_unit_id
        if not self.act(CreateUnit("crew", f"Crew {unit_id}")):
            return
        for pid in sorted(root, reverse=True)[:CREW]:
            self.act(MoveMember(pid, unit_id))
        self.act(AssignUnit(unit_id, target))

    def open_cell(self) -> None:
        org = self.state.sub(OrgState)
        if any(u.kind == "cell" for u in org.units):
            return
        unit_id = org.next_unit_id
        if not self.act(CreateUnit("cell", CELL_NAME)):
            return
        for pid in self._root()[:CELL_MEMBERS]:
            self.act(MoveMember(pid, unit_id))

    def lieutenant(self) -> None:
        """A member of holder rank who holds no plaza, promoting the longest-serving member if
        none is (a successor if the leader is taken)."""
        rank = self.data.balance.council.holder_min_rank
        council = self.state.sub(Council)
        me = player_person(self.state)
        others = [
            p
            for p in self.state.sub(Members).active_ids(PLAYER_ORG_ID)
            if p != me and council.holder(p) is None
        ]

        def ranked(pid: int) -> bool:
            p = self.state.sub(Members).person(pid)
            return p is not None and rank_at_least(self.data, p.level, rank)

        if any(ranked(pid) for pid in others):
            return
        for pid in others:
            while not ranked(pid):
                if not self.act(Promote(pid)):
                    break
            if ranked(pid):
                return

    # --- months ----------------------------------------------------------------------------

    def month(self) -> None:
        if self.state.turn == 0:
            for action in START_MOVES:
                self.act(action)
        self.recruit()
        if self.state.turn >= FIRST_CREW_TURN and self.state.turn % 12 == 0:
            self.crew()
        if stage(self.state, self.data) >= 2:
            self.open_cell()
            self.lieutenant()
        saves.run_turn(self.path, self.data)
        write_month(self.path, self.data, self.adapter, self.meter)  # the words, as the API
        self.state, _ = saves.read_state(self.path)

    def reached(self) -> bool:
        """The start's position at the handover: active, at the start's stage, the player
        leading and not in custody."""
        s = self.state
        return (
            is_active(s)
            and stage(s, self.data) == self.start.stage
            and s.sub(Council).standing == LEADER
            and not cases_summary(s, self.data).custody
        )


def handover_turn(data: GameData, start: Start) -> int:
    first = data.scenarios.scenario(data.scenarios.default_scenario)
    assert first is not None
    y0, m0 = first.start_ym
    return (start.handover_ym[0] - y0) * 12 + start.handover_ym[1] - m0


def remove_save(save_dir: Path, slug: str) -> None:
    path = saves.save_path(save_dir, slug)
    backup.wait(path)
    live.forget(path)
    for suffix in ("", "-wal", "-shm"):
        Path(f"{path}{suffix}").unlink(missing_ok=True)
    shutil.rmtree(save_dir / "backups" / slug, ignore_errors=True)


def build(
    save_dir: Path,
    slug: str,
    start: Start,
    args: NewGameArgs,
    data: GameData,
    seed: int | None = None,
    progress: Progress | None = None,
) -> Built:
    """Build `start` as the save `slug`: the seed asked for (random when None), then derived
    seeds; raises `StartNotReachedError` (removing the attempt) when none reaches it."""
    base = secrets.randbelow(MAX_SEED + 1) if seed is None else seed
    months = handover_turn(data, start)
    tried: list[int] = []
    for k in range(start.seed_tries):
        used = (base + start.seed_step * k) % (MAX_SEED + 1)
        tried.append(used)
        saves.create_save(
            save_dir,
            slug,
            org_name=args.org_name,
            leader_name=args.leader_name,
            background=args.background,
            data=data,
            difficulty=args.difficulty,
            ironman=args.ironman,
            seed=used,
            leader_age=args.leader_age,
        )
        path = saves.open_save(save_dir, slug)
        builder = Builder(path, data, start)
        while builder.state.turn < months and is_active(builder.state):
            builder.month()
            if progress is not None:
                progress(builder.state.turn, months, used)
        if builder.reached():
            token = new_token()
            saves.set_start(path, SaveStart(start.id, months, seed, used, token))
            return Built(slug, used, tuple(tried), months, token)
        remove_save(save_dir, slug)
    raise StartNotReachedError(
        f"{start.name}: no seed reached the position (tried {', '.join(map(str, tried))})"
    )


def snapshot_line(state: CoreState, data: GameData) -> str:
    """A one-line reading of a built start from shown counts (for the seed readings)."""
    members = len(state.sub(Members).active_ids(PLAYER_ORG_ID))
    plazas = len(state.sub(Territory).held_ids())
    return f"members {members}, stage {stage(state, data)}, plazas {plazas}"
