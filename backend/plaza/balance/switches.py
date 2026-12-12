"""PL-M9c: the game's equivalence switches (`agency`, `rivals`, `conflict`, `events`
`.enabled`), turned off for a calibration run as each target's brief measured it. The same
switches as `tests/support.py`'s `*_disabled` helpers; the data files are not changed."""

from __future__ import annotations

from typing import Final

from simcore.data import DataSet

from plaza.sim.data_models import GameData

SWITCHES: Final = ("agency", "rivals", "conflict", "events")


def switched_off(data: GameData, off: tuple[str, ...]) -> GameData:
    """`data` with `<section>.enabled: false` for each of `off`."""
    if not off:
        return data
    updates = {}
    for key in off:
        if key not in SWITCHES:
            raise ValueError(f"no switch {key!r}")
        updates[key] = getattr(data.balance, key).model_copy(update={"enabled": False})
    balance = data.balance.model_copy(update=updates)
    sections = dict(data._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))
