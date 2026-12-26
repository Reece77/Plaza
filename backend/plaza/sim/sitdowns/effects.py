"""What a running term does, read in one place by each system (PL-M15; ADR PL-0023 section 5).
None of these draws, and each returns what it was given when no term runs."""

from __future__ import annotations

from typing import Final

from simcore.state import CoreState

from plaza.sim.conflict_state import Conflict
from plaza.sim.sitdowns.state import COUNCIL, PRODUCER, SUPPLIER, TOLL, Sitdowns, Term

PLAYER: Final = 1  # tunable-exempt: the player's organisation (plaza.sim.state.PLAYER_ORG_ID)
BP: Final = 10_000  # tunable-exempt
HUNDREDTHS: Final = 100  # tunable-exempt: council support is held in hundredths


def cut(amount: int, term: Term | None) -> int:
    return amount if term is None else amount * (BP - term.value) // BP


def supplier_term(state: CoreState, supplier_id: int) -> Term | None:
    """The agreed cut on a supplier's price this month."""
    return state.sub(Sitdowns).term(SUPPLIER, supplier_id, state.turn)


def producer_term(state: CoreState, producer_id: int, turn: int) -> Term | None:
    """The agreed cut on a producer's offer for the month `turn`."""
    return state.sub(Sitdowns).term(PRODUCER, producer_id, turn)


def toll_term(state: CoreState, rival_id: int) -> Term | None:
    """The agreed cut on a rival's toll; none while the two are at war."""
    term = state.sub(Sitdowns).term(TOLL, rival_id, state.turn)
    if term is None or state.sub(Conflict).at_war(PLAYER, rival_id) is not None:
        return None
    return term


def council_support(state: CoreState, motion_id: int, person_id: int) -> float:
    """What a sit-down added to one member's vote on one motion."""
    term = state.sub(Sitdowns).term(COUNCIL, motion_id, state.turn, person_id)
    return 0.0 if term is None else term.value / HUNDREDTHS
