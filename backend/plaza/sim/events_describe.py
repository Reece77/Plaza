"""An event's choices as plain words (PL-M8 sub-task 11; TST formulas.md 23.2 through
`simcore.events.describe`).

Each effect is described at the value the choice will apply (clamped to its severity's cap, as
`Resolver.apply_choice` does). Values the player sees as numbers elsewhere are given as numbers
(dirty cash, a plaza's control and loyalty, council confidence); values the player sees only as
bands are given as a direction (morale, heat, press attention, a rival's relation), so no
description says more than the screens do (SC-0008). Caps, trigger strengths and hidden values
are never shown.
"""

from __future__ import annotations

from typing import Final

from simcore.events.catalog import parse_target
from simcore.events.describe import DO_NOTHING, MINUS, choice_texts, signed
from simcore.events.formulas import clamp_effect
from simcore.events.models import Effect, EventChoice, GameEvent
from simcore.state import CoreState

from plaza.sim.council import name_of, plaza_name
from plaza.sim.data_models import GameData
from plaza.sim.events_catalog import (
    ACCEPT_TRUCE,
    CALM_WAR,
    CASH,
    CATALOG,
    CONFIDENCE,
    CONTROL,
    DECLINE_TRUCE,
    ESCALATE_WAR,
    HEAT,
    LOYALTY,
    MEMBER_LEAVES,
    MORALE,
    ORGANISATION,
    PLAZA,
    PRESS,
    RELATION,
    RIVAL,
)
from plaza.sim.events_world import money_text
from plaza.sim.rivals_state import Rivals
from plaza.sim.structure import org_view

FOLLOW_UP: Final = "follow_up"
EVERYONE: Final = "everyone"

__all__: Final = ["DO_NOTHING", "choice_lines", "effect_line"]


def _who(state: CoreState, data: GameData, kind: str, ids: tuple[int, ...]) -> str:
    if kind == ORGANISATION or not ids:
        return EVERYONE
    if kind == "unit":
        units = org_view(state).units
        return units[ids[0]].name if ids[0] in units else "a crew"
    if kind == PLAZA:
        return plaza_name(data, ids[0])
    if kind == RIVAL:
        rival = state.sub(Rivals).rival(ids[0])
        return "a rival" if rival is None else rival.name
    return " and ".join(n for n in (name_of(state, i) for i in ids) if n) or "a member"


def _direction(value: float, up: str, down: str) -> str:
    return up if value >= 0 else down


def effect_line(state: CoreState, data: GameData, event: GameEvent, effect: Effect) -> str:
    """One effect in the player's words."""
    kind, ids = parse_target(effect.target)
    who = _who(state, data, kind, ids)
    value = clamp_effect(
        CATALOG,
        effect.type,
        effect.value,
        event.severity,
        data.balance.events,
        event.cash_base_cents,
    )
    on = "the organisation" if who == EVERYONE else who
    t = effect.type
    if t == CASH:
        cents = round(value)
        return f"{'+' if cents >= 0 else MINUS}{money_text(abs(cents))} dirty cash"
    if t == MORALE:
        return f"{_direction(value, 'Raises', 'Lowers')} morale for {who}"
    if t == HEAT:
        return f"{_direction(value, 'Raises', 'Lowers')} heat on {on}"
    if t == PRESS:
        return f"{_direction(value, 'Raises', 'Lowers')} press attention"
    if t == CONTROL:
        return f"{signed(value)} control in {who}"
    if t == LOYALTY:
        return f"{signed(value)} loyalty in {who}"
    if t == CONFIDENCE:
        return f"{signed(value)} council confidence" + ("" if who == EVERYONE else f" in {who}")
    if t == RELATION:
        return f"{_direction(value, 'Improves', 'Worsens')} relations with {who}"
    if t == MEMBER_LEAVES:
        return f"{who} leaves the organisation"
    if t == ACCEPT_TRUCE:  # PL-M8b: PL-M7b's war actions
        return "Accepts the truce"
    if t == DECLINE_TRUCE:
        return "Declines the truce"
    if t == ESCALATE_WAR:
        return "Raises the war's intensity a step"
    if t == CALM_WAR:
        return "Keeps the war at pressure, with no extra spending"
    if t == FOLLOW_UP:
        return "More follows next month"
    return t


def choice_lines(
    state: CoreState, data: GameData, event: GameEvent, choice: EventChoice
) -> list[str]:
    """A choice's lines: each effect, or the do-nothing line."""
    return choice_texts(choice, lambda e: effect_line(state, data, event, e))
