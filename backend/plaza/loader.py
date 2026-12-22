"""Reads Plaza's YAML data and validates it through sim-core's DataRegistry (TST ADR-0008).
Outside the sim: invalid data fails at start-up."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from simcore.kernel.errors import InvalidDataError
from simcore.state import CoreState

from plaza.config import get_settings
from plaza.sim.corridors import live_data
from plaza.sim.data_models import SECTIONS, GameData, check_consistency, registry
from plaza.sim.world_data import check_world


def _read(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        loaded = yaml.safe_load(fh)
    if not isinstance(loaded, dict):
        raise InvalidDataError(f"{path.name} must hold a mapping")
    return loaded


def _read_dir(path: Path) -> dict[str, Any]:
    """A section kept as a folder of files (PL-M8: `events/`): each file's `templates`, joined
    in file-name order."""
    templates: list[Any] = []
    for file in sorted(path.glob("*.yaml")):
        templates += _read(file).get("templates", [])
    return {"templates": templates}


def load_game_data(data_dir: Path) -> GameData:
    """One section per file, `<section>.yaml` in `data_dir`, or per folder (`events/`)."""
    raw = {
        name: _read_dir(data_dir / name)
        if (data_dir / name).is_dir()
        else _read(data_dir / f"{name}.yaml")
        for name, _model in SECTIONS
    }
    data = GameData(registry().load(raw))
    try:
        check_world(data.plazas, data.products, data.markets, data.agencies, data.policy_shocks)
    except ValueError as exc:
        raise InvalidDataError(f"world data: {exc}") from exc
    check_consistency(data)
    return data


@lru_cache(maxsize=1)
def game_data() -> GameData:
    return load_game_data(get_settings().data_dir)


def data_for(state: CoreState) -> GameData:
    """The data a save is read with: `game_data()` with the regions it has entered (PL-M14;
    `plaza.sim.corridors.live_data`). Every view of a loaded save goes through here."""
    return live_data(state, game_data())
