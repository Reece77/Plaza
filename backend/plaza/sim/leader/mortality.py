"""The leader's death (PL-M18 sub-task 10; ADR PL-0021 section 8; ADR PL-0011 question 9).
Ported as PATTERN from Tech Startup Tycoon `docs/formulas.md` 52 (mortality from a life table,
scaled) and Partner Track `backend/ptk/sim/founder/life.py` at `0bf57f6`.

- **Of age:** each January from `leader.mortality.from_age`, the life table's chance x `mult`,
  scaled by stress (`stress_lo` at 0 rising to `stress_hi` at 100) and by family time (down by
  `family_relief` at full time with a partner). Drawn on `leader_life`, key
  `(person_id, 0, year)`.
- **At very high personal heat:** while the leader's own heat is at `leader.risk.band` or
  above and the organisation is at war, the leader is warned (shown). From the second warning
  month in a row, unless the player answered the warning this month or the leader is gone to
  ground, the leader may die at `risk.death_bp` x the protection's `risk_bp`, drawn on
  `leader_life`, key `(person_id, 1, turn)`.

The chances and draws are never stored or shown (SC-0008); the warning is.
"""

from __future__ import annotations

from typing import Final

import numpy as np
from simcore.kernel.calendar import MONTHS_PER_YEAR
from simcore.kernel.rng import RngFactory

from plaza.sim.data_models import GameData
from plaza.sim.leader.config import STRESS_MAX
from plaza.sim.leader.state import LeaderLife

BP: Final = 10_000  # tunable-exempt: basis points in one
OF_AGE: Final = 0  # tunable-exempt: the key's second element for death of age
AT_RISK: Final = 1  # tunable-exempt: ... and for death at very high personal heat


def life_draw(rng: RngFactory, turn: int, person_id: int, kind: int, n: int) -> np.random.Generator:
    """The stream's one call site (TST ADR-0013)."""
    return rng.stream(turn, "leader_life", person_id, kind, n)


def age_years(turn: int, birth_turn: int) -> int:
    return (turn - birth_turn) // MONTHS_PER_YEAR


def age_chance(
    data: GameData, age: int, strain: float, family_time: int, has_partner: bool
) -> float:
    """The yearly chance of death of age (hidden)."""
    mb = data.balance.leader.mortality
    if age < mb.from_age:
        return 0.0
    stress = min(1.0, max(0.0, strain / STRESS_MAX))
    scale = mb.stress_lo + (mb.stress_hi - mb.stress_lo) * stress
    eb = data.balance.leader.energy
    if has_partner and eb.family_time_max > 0:
        scale *= 1 - mb.family_relief * min(1.0, family_time / eb.family_time_max)
    return min(1.0, mb.chance(age) * mb.mult * scale)


def dies_of_age(
    rng: RngFactory,
    turn: int,
    year: int,
    data: GameData,
    life: LeaderLife,
    age: int,
    strain: float,
    has_partner: bool,
) -> bool:
    chance = age_chance(data, age, strain, life.family_time, has_partner)
    if chance <= 0:
        return False
    return bool(life_draw(rng, turn, life.person_id, OF_AGE, year).random() < chance)


def risk_chance(data: GameData, life: LeaderLife, turn: int) -> float:
    """This month's chance of death at very high personal heat (hidden); 0 unless the warning
    has run two months and was not answered this month."""
    rb = data.balance.leader.risk
    if life.warning_months < 2 or life.answered_turn == turn or life.ground_until > turn:
        return 0.0
    protection = data.leader.protection(life.protection)
    return rb.death_bp * protection.risk_bp / (BP * BP)


def dies_at_risk(rng: RngFactory, turn: int, data: GameData, life: LeaderLife) -> bool:
    chance = risk_chance(data, life, turn)
    if chance <= 0:
        return False
    return bool(life_draw(rng, turn, life.person_id, AT_RISK, turn).random() < chance)
