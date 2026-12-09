"""Plaza's own Alembic chain (SC-0009): one linear chain from schema v1, its head matches
the models exactly, and it upgrades and downgrades cleanly."""

from __future__ import annotations

from pathlib import Path

from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from simcore_db.migrate import Migrator
from simcore_db.session import make_engine

from plaza.config import SQLITE_SYNC_ENV
from plaza.db import saves
from plaza.db.models import Base
from plaza.db.saves import MIGRATIONS_DIR, MIGRATOR, SAVE_SUFFIX
from plaza.sim.data_models import GameData
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.supply_state import ROOT_CREW, Supply
from plaza.sim.territory_state import Territory
from tests.support import make_save


def _script() -> ScriptDirectory:
    return ScriptDirectory.from_config(MIGRATOR._config())


def test_the_chain_is_linear_from_0001() -> None:
    script = _script()
    assert script.get_heads() == [MIGRATOR.head_revision()]
    revisions = list(script.walk_revisions())  # head first
    assert revisions[-1].revision == "0001_initial" and revisions[-1].down_revision is None
    for rev in revisions:
        assert not isinstance(rev.down_revision, tuple), "no merge revisions"
    files = sorted(p.name for p in (MIGRATIONS_DIR / "versions").glob("*.py"))
    assert len(files) == len(revisions)
    assert [r.revision for r in reversed(revisions)] == [f.removesuffix(".py") for f in files]


def test_head_matches_the_models(tmp_path: Path) -> None:
    path = tmp_path / f"m{SAVE_SUFFIX}"
    migrator = Migrator(MIGRATIONS_DIR, suffix=SAVE_SUFFIX, sync_env=SQLITE_SYNC_ENV)
    migrator.upgrade_new(path)
    engine = make_engine(path, SQLITE_SYNC_ENV)
    try:
        with engine.connect() as conn:
            diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    finally:
        engine.dispose()
    assert diff == []


def test_downgrade_to_base_and_up_again(tmp_path: Path) -> None:
    path = tmp_path / f"d{SAVE_SUFFIX}"
    migrator = Migrator(MIGRATIONS_DIR, suffix=SAVE_SUFFIX, sync_env=SQLITE_SYNC_ENV)
    migrator.upgrade_new(path)
    migrator.downgrade(path, "base")
    assert migrator.current_revision(path) is None
    migrator.ensure_current(path)
    assert migrator.current_revision(path) == migrator.head_revision()


def test_a_save_from_before_territory_is_brought_forward(save_dir: Path, data: GameData) -> None:
    """PL-M3a's 0005: a save made at schema v4 holds the start plaza, its members gain
    familiarity with every plaza (home at the rank's middle) and reveal records for it, and
    it loads and plays on."""
    path = make_save(save_dir, data)
    saves.run_turn(path, data)
    MIGRATOR.downgrade(path, "0004_structure")
    MIGRATOR.forget(path)
    MIGRATOR.ensure_current(path)
    state, _ = saves.read_state(path)
    terr = state.sub(Territory)
    start = data.plazas.plaza(data.balance.territory.start_plaza)
    assert start is not None and terr.home_plaza_id == start.id
    assert [h.plaza_id for h in terr.holds] == [start.id] and terr.holds[0].held
    members = state.sub(Members)
    keys = data.people.area_keys
    for person in members.people:
        assert tuple(k for k, _ in person.familiarity.items) == keys
        span = data.balance.people.levels[person.level].home_familiarity
        assert span is not None
        assert person.familiarity[start.key] == (span.lo + span.hi) / 2
    for reveal in members.reveals:
        fam = [k for k, _ in reveal.attributes if k.startswith("fam:")]
        assert fam == [f"fam:{k}" for k in keys]
    saves.run_turn(path, data)  # plays on


def test_a_save_from_before_supply_is_brought_forward(save_dir: Path, data: GameData) -> None:
    """PL-M3b's 0006: a save made at schema v5 gains the start site in its home plaza, worked
    by the root (small_lab for a producer), with no suppliers yet; the first month generates
    them and it plays on."""
    path = make_save(save_dir, data, background="producer")
    saves.run_turn(path, data)
    MIGRATOR.downgrade(path, "0005_territory")
    MIGRATOR.forget(path)
    MIGRATOR.ensure_current(path)
    state, _ = saves.read_state(path)
    supply = state.sub(Supply)
    (site,) = supply.sites
    assert (site.id, site.plaza_id, site.tier, site.product) == (
        1,
        state.sub(Territory).home_plaza_id,
        "small_lab",
        "cannabis",
    )
    assert site.crew_unit_id == ROOT_CREW and site.suppliers == () and supply.next_site_id == 2
    assert supply.suppliers == ()
    saves.run_turn(path, data)  # plays on, generating suppliers
    state, _ = saves.read_state(path)
    supply = state.sub(Supply)
    assert supply.suppliers and supply.sites[0].suppliers
    assert supply.sites[0].last_turn == state.turn - 1


def test_a_save_from_before_logistics_is_brought_forward(save_dir: Path, data: GameData) -> None:
    """PL-M3c's 0008: a save made at schema v7 loads with no routes and the start route not
    yet opened; its first month opens the start route and it plays on, shipping lots."""
    path = make_save(save_dir, data)
    saves.run_turn(path, data)
    MIGRATOR.downgrade(path, "0007_books")
    MIGRATOR.forget(path)
    MIGRATOR.ensure_current(path)
    state, _ = saves.read_state(path)
    assert state.sub(Logistics) == Logistics()
    saves.run_turn(path, data)
    state, _ = saves.read_state(path)
    logistics = state.sub(Logistics)
    assert logistics.started
    assert [r.route_id for r in logistics.routes] == [data.balance.logistics.start_route]
    assert logistics.routes[0].last_turn == state.turn - 1


def test_a_save_from_before_the_council_is_brought_forward(save_dir: Path, data: GameData) -> None:
    """PL-M6's 0009: a save made at schema v8 gains a council not yet started and no holders;
    the next month starts it with the balance's rule and mandate, and it plays on."""
    from plaza.sim.council_state import Council

    path = make_save(save_dir, data)
    saves.run_turn(path, data)
    MIGRATOR.downgrade(path, "0008_logistics")
    MIGRATOR.forget(path)
    MIGRATOR.ensure_current(path)
    state, _ = saves.read_state(path)
    council = state.sub(Council)
    assert not council.started and council.holders == () and council.standing == "leader"
    saves.run_turn(path, data)
    state, _ = saves.read_state(path)
    council = state.sub(Council)
    cb = data.balance.council
    assert council.started and council.rate_bp == cb.tribute.start_rate_bp
    assert council.mandate == cb.expansion.start_mandate


def test_a_save_from_before_imports_is_brought_forward(save_dir: Path, data: GameData) -> None:
    """PL-M7c's 0014: a save made at schema v13 loads with no producers and imports not yet
    started; its next month generates the producers, with their first offers, and plays on."""
    from plaza.sim.imports_state import Imports

    path = make_save(save_dir, data)
    saves.run_turn(path, data)
    MIGRATOR.downgrade(path, "0013_conflict")
    MIGRATOR.forget(path)
    MIGRATOR.ensure_current(path)
    state, _ = saves.read_state(path)
    assert state.sub(Imports) == Imports()
    saves.run_turn(path, data)
    state, _ = saves.read_state(path)
    imports = state.sub(Imports)
    assert imports.started
    assert len(imports.producers) == data.balance.imports.producers.count
    assert imports.offers
