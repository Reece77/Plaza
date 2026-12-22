"""PL-M7a sub-tasks 2-3: the five rivals generated at New game (sizes, homes and holdings
never on or beside the start plaza, names from the fictional lists, starting cash under their
own entity ids), keyed draws, saves made before PL-M7a, splinters as rivals and `holder_of`."""

from __future__ import annotations

from dataclasses import replace

from simcore.kernel.hidden import check_public
from simcore.state import state_digest
from simcore.state.codec import decode, encode

from plaza.sim.corridors_state import Corridors
from plaza.sim.council_state import Council, Splinter
from plaza.sim.data_models import GameData
from plaza.sim.holders import SPLINTER_HOLDER, claimant_of, holder_of, holders
from plaza.sim.rivals_gen import distances, ensure_rivals, splinter_rival
from plaza.sim.rivals_state import (
    FIGURE_ID_BASE,
    GENERATED,
    SPLINTER,
    Figure,
    Holding,
    Pool,
    Rival,
    Rivals,
)
from plaza.sim.setup import new_game
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.territory_state import UNALIGNED, Territory
from tests.support import rivals_disabled, started


def _game(data: GameData, seed: int = 7):  # type: ignore[no-untyped-def]
    return new_game(
        name="g",
        master_seed=seed,
        org_name="The Organisation",
        leader_name="The Leader",
        background="smuggler",
        scenario_id=data.scenarios.default_scenario,
        difficulty=data.scenarios.default_difficulty,
        ironman=False,
        data=data,
    )


def test_new_game_generates_five_rivals_by_size(data: GameData) -> None:
    rivals = started(data).sub(Rivals)
    assert rivals.generated
    assert [r.id for r in rivals.rivals] == [100, 101, 102, 103, 104]
    assert [r.size for r in rivals.rivals] == list(data.balance.rivals.generation.sizes)
    assert all(r.kind == GENERATED and r.active for r in rivals.rivals)
    assert [r.ordinal for r in rivals.rivals] == [0, 1, 2, 3, 4]
    for r in rivals.rivals:
        size = data.rivals.size(r.size)
        assert r.members == sum(size.pools.values())
        assert len(r.figures) == size.lieutenants + 1
        assert len(r.routes) == size.routes
        assert 1 <= len(r.held_ids()) <= size.plazas
        assert r.body.leader_id == r.figures[0].person_id >= FIGURE_ID_BASE
        assert r.personality != data.rivals.splinter_personality


def test_holdings_are_never_on_or_beside_the_start_plaza(data: GameData) -> None:
    start = data.plazas.plaza(data.balance.territory.start_plaza)
    assert start is not None
    dist = distances(data, start.key)
    keys = {p.id: p.key for p in data.plazas.plazas}
    for seed in range(1, 11):
        state = _game(data, seed).state
        seen: set[int] = set()
        for r in state.sub(Rivals).rivals:
            for pid in r.held_ids():
                assert dist[keys[pid]] >= 2, (seed, r.id, pid)
                assert pid not in seen  # one holder per plaza
                seen.add(pid)
                assert data.plazas.plaza(keys[pid]).country == start.country  # type: ignore[union-attr]
        assert not seen & set(state.sub(Territory).held_ids())


def test_names_come_from_the_fictional_lists(data: GameData) -> None:
    names = data.rivals.names
    pools = data.names.names[names.surname_pool]
    for seed in range(1, 6):
        for r in _game(data, seed).state.sub(Rivals).rivals:
            assert any(w in r.name for w in names.places) or any(s in r.name for s in pools.last), (
                r.name
            )
            for f in r.figures:
                first, last = f.name.split(" ", 1)
                assert first in pools.first and last in pools.last
        rivals = _game(data, seed).state.sub(Rivals).rivals
        assert len({r.name for r in rivals}) == len(rivals)


def test_each_rival_starts_with_its_cash_under_its_own_id(data: GameData) -> None:
    game = _game(data)
    by_entity: dict[int, int] = {}
    for e in game.ledger_entries:
        assert sum(line.amount for line in e.lines) == 0
        by_entity[e.entity_id] = by_entity.get(e.entity_id, 0) + sum(
            line.amount for line in e.lines if line.amount > 0
        )
    for r in game.state.sub(Rivals).rivals:
        size = data.rivals.size(r.size)
        assert by_entity[r.id] == size.dirty_cents + size.clean_cents


def test_same_seed_same_rivals_and_keyed_draws(data: GameData) -> None:
    a = _game(data, 3).state.sub(Rivals)
    b = _game(data, 3).state.sub(Rivals)
    assert encode(a) == encode(b)
    c = _game(data, 4).state.sub(Rivals)
    assert encode(a) != encode(c)


def test_one_rivals_draws_do_not_move_when_another_is_dropped(data: GameData) -> None:
    """Draws are keyed by org index: dropping the last size leaves the others' names,
    personalities and figures as they were."""
    gen = data.balance.rivals.generation
    fewer = data.balance.rivals.model_copy(
        update={"generation": gen.model_copy(update={"sizes": gen.sizes[:-1]})}
    )
    from simcore.data import DataSet

    sections = dict(data._set._sections)
    sections["balance"] = data.balance.model_copy(update={"rivals": fewer})
    small = GameData(DataSet(sections))  # type: ignore[arg-type]
    full = _game(data, 5).state.sub(Rivals).rivals
    less = _game(small, 5).state.sub(Rivals).rivals
    assert len(less) == len(full) - 1
    for x, y in zip(less, full, strict=False):
        assert (x.name, x.personality, x.figures) == (y.name, y.personality, y.figures)


def test_the_player_draws_do_not_move(data: GameData) -> None:
    """Rivals draw last, on their own stream: every other sub-state is as with rivals off."""
    on = _game(data, 2).state
    off = _game(rivals_disabled(data), 2).state
    assert not off.sub(Rivals).generated and off.sub(Rivals).rivals == ()
    # PL-M14: the regions' holders are named after the rivals, so never like one of them
    on, off = on.with_sub(Corridors()), off.with_sub(Corridors())
    assert state_digest(on.with_sub(Rivals())) == state_digest(off)


def test_a_save_made_before_m7a_gains_its_rivals_with_the_same_draws(data: GameData) -> None:
    game = _game(data, 6)
    old = game.state.with_sub(Rivals())  # as loaded from a save without rival rows
    again, entries = ensure_rivals(old, rng_factory(old.meta.master_seed), data)
    assert encode(again.sub(Rivals)) == encode(game.state.sub(Rivals))
    assert len(entries) == len(game.ledger_entries) - 1  # the player's stake is not repeated
    once_more, more = ensure_rivals(again, rng_factory(old.meta.master_seed), data)
    assert once_more is again and more == ()


def test_splinter_records_become_splinter_rivals(data: GameData) -> None:
    state = started(data).with_sub(Rivals())
    free = next(
        p.id
        for p in data.plazas.plazas
        if p.country == "MX" and holder_of(state, p.id) == UNALIGNED and p.id != 4
    )
    council = state.sub(Council)
    splinter = Splinter(1, leader_id=999, plaza_id=free, members=6, split_turn=0, challenge_id=1)
    state = state.with_sub(replace(council, splinters=(splinter,)))
    assert holder_of(state, free) == SPLINTER_HOLDER
    state, _ = ensure_rivals(state, rng_factory(state.meta.master_seed), data)
    rivals = state.sub(Rivals)
    made = [r for r in rivals.rivals if r.kind == SPLINTER]
    assert len(made) == 1
    r = made[0]
    assert r.personality == data.rivals.splinter_personality
    assert r.held_ids() == (free,) and r.members == 6
    assert r.relation(PLAYER_ORG_ID) < 0
    assert holder_of(state, free) == r.id
    assert any(m.action == "split" for m in rivals.news)


def test_a_new_splinter_takes_the_next_ordinal_and_id(data: GameData) -> None:
    state = started(data)
    rng = rng_factory(state.meta.master_seed)
    state, first = splinter_rival(
        state, rng, data, leader_name="Ana Ruiz", plaza_id=None, members={"courier": 3},
        parent_id=PLAYER_ORG_ID, turn=12,
    )  # fmt: skip
    state, second = splinter_rival(
        state, rng, data, leader_name="Luis Vega", plaza_id=None, members={"courier": 3},
        parent_id=PLAYER_ORG_ID, turn=12,
    )  # fmt: skip
    assert (first.id, second.id) == (105, 106)
    assert (first.ordinal, second.ordinal) == (0, 1)
    assert first.rival_key != second.rival_key
    assert first.figures[0].name == "Ana Ruiz" and "Ruiz" in first.name


def test_holder_of_answers_player_rival_or_unaligned(data: GameData) -> None:
    state = started(data)
    start = data.balance.territory.start_plaza
    start_id = data.plazas.plaza(start).id  # type: ignore[union-attr]
    assert holder_of(state, start_id) == PLAYER_ORG_ID
    table = holders(state)
    for r in state.sub(Rivals).rivals:
        for pid in r.held_ids():
            assert holder_of(state, pid) == r.id == table[pid]
    free = [p.id for p in data.plazas.plazas if p.id not in table]
    assert free and all(holder_of(state, pid) == UNALIGNED for pid in free)
    # a rival's claim is not a hold
    r = state.sub(Rivals).rivals[0]
    claimed = r.put_holding(Holding(free[0], r.figures[0].person_id, 0, claim=True))
    state = state.with_sub(state.sub(Rivals).put(claimed))
    assert holder_of(state, free[0]) == UNALIGNED
    assert claimant_of(state, free[0]) == r.id


def test_the_rivals_state_round_trips_and_hides_its_values(data: GameData) -> None:
    rivals = started(data).sub(Rivals)
    assert decode(Rivals, encode(rivals)) == rivals
    for cls in (Rival, Figure, Pool, Holding):
        hidden = {"leadership", "security", "control_bp", "loyalty_bp", "heat_bp", "morale"}
        assert any(name in cls.__dataclass_fields__ for name in hidden) or cls is Rival
    try:
        check_public(rivals.rivals[0])
    except Exception:
        return
    raise AssertionError("a rival record with hidden values passed check_public")
