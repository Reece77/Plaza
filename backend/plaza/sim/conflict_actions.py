"""The player's war and alliance actions (PL-M7b sub-tasks 16, 20 and 21; TST ADR-0014:
immediate actions).

- `set_war_intensity(war_id, level)`: the player's side of a war fights at pressure, open
  conflict or all-out from the next conflict phase.
- `set_war_spending(war_id, monthly_cents)`: extra dirty cash a month for the war, a strength
  term (`spending_unit_cents` of it a plaza is one unit), paid in the conflict phase.
- `propose_truce(war_id)`: the rival answers at once with one uniform on `war`, keyed
  `(war_id, TRUCE_KEY, sequence)`, against `truce_chance_bp`; accepted, the war ends as it
  stands and a truce holds for `truce.months`. Once a month in each war (PL-M15).
- `answer_truce(war_id, accept)`: the player's answer to a rival's pending offer.
- `propose_alliance(rival_id)`: the rival answers by relation and shared enemies (no draw).
- `break_alliance(alliance_id)`: a council matter (question 16). With a council of
  `council.min_members` seated or more, a `break_alliance` motion is opened and voted in the
  next council phase; with none, the leader decides and it breaks at once.

Each is refused with a domain error and no change when a rule is broken.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.log import LogItem, inbox_item
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.conflict import (
    TRUCE_KEY,
    alliance_refusal,
    break_alliance,
    end_war,
    form_alliance,
    log_item,
    org_name,
    truce_chance_bp,
    war_gen,
)
from plaza.sim.conflict_data import BP
from plaza.sim.conflict_state import TRUCE, Conflict, War
from plaza.sim.corridor_politics import answer_offer
from plaza.sim.data_models import GameData
from plaza.sim.errors import ConflictRuleError, RivalNotFoundError, WarNotFoundError
from plaza.sim.rivals_data import INTENSITIES
from plaza.sim.rivals_state import Rivals
from plaza.sim.sitdowns.state import Sitdowns
from plaza.sim.state import PLAYER_ORG_ID

BREAK_MOTION: Final = "break_alliance"


@dataclass(frozen=True, slots=True)
class SetWarIntensity:
    war_id: int
    level: str  # pressure, open_conflict or all_out
    kind: Literal["set_war_intensity"] = "set_war_intensity"


@dataclass(frozen=True, slots=True)
class SetWarSpending:
    war_id: int
    monthly_cents: int
    kind: Literal["set_war_spending"] = "set_war_spending"


@dataclass(frozen=True, slots=True)
class ProposeTruce:
    war_id: int
    kind: Literal["propose_truce"] = "propose_truce"


@dataclass(frozen=True, slots=True)
class AnswerTruce:
    war_id: int
    accept: bool
    kind: Literal["answer_truce"] = "answer_truce"


@dataclass(frozen=True, slots=True)
class ProposeAlliance:
    rival_id: int
    kind: Literal["propose_alliance"] = "propose_alliance"


@dataclass(frozen=True, slots=True)
class BreakAlliance:
    alliance_id: int
    kind: Literal["break_alliance"] = "break_alliance"


@dataclass(frozen=True, slots=True)
class AnswerAlliance:
    """PL-M14: the answer to a rival's offer of alliance (`plaza.sim.corridor_politics`)."""

    rival_id: int
    accept: bool
    kind: Literal["answer_alliance"] = "answer_alliance"


type ConflictAction = (
    SetWarIntensity
    | SetWarSpending
    | ProposeTruce
    | AnswerTruce
    | ProposeAlliance
    | BreakAlliance
    | AnswerAlliance
)
type Outcome = tuple[CoreState, tuple[LogItem, ...]]
type Handler = Callable[[CoreState, ConflictAction, GameData, RngFactory, int], Outcome]

REFUSALS: Final = {
    "self": "an organisation cannot ally with itself",
    "allied": "already allied",
    "at_war": "the two are at war",
    "betrayed": "it has not forgotten a broken alliance",
    "gone": "the organisation is gone",
    "refused": "it refused",
}


def player_war(state: CoreState, war_id: int) -> War:
    """An active war the player is part of, or `WarNotFoundError`."""
    war = state.sub(Conflict).war(war_id)
    if war is None or war.side_of(PLAYER_ORG_ID) is None:
        raise WarNotFoundError(f"no war {war_id}")
    if not war.active:
        raise ConflictRuleError(f"war {war_id} has ended")
    return war


def _check_enabled(data: GameData) -> None:
    if not data.balance.conflict.enabled:
        raise ConflictRuleError("conflict is switched off")


def set_war_intensity(
    state: CoreState, action: ConflictAction, data: GameData, rng: RngFactory, seq: int
) -> Outcome:
    assert isinstance(action, SetWarIntensity)
    war = player_war(state, action.war_id)
    if action.level not in INTENSITIES:
        raise ConflictRuleError(f"no intensity {action.level!r}")
    side = war.side_of(PLAYER_ORG_ID)
    assert side is not None
    war = war.with_intensity(side, action.level)
    item = log_item(state.turn, "war_intensity_set", war.id, level=action.level)
    return state.with_sub(state.sub(Conflict).put_war(war)), (item,)


def set_war_spending(
    state: CoreState, action: ConflictAction, data: GameData, rng: RngFactory, seq: int
) -> Outcome:
    assert isinstance(action, SetWarSpending)
    war = player_war(state, action.war_id)
    limit = data.balance.conflict.max_spending_cents
    if not 0 <= action.monthly_cents <= limit:
        raise ConflictRuleError(f"spending must be between 0 and {limit} cents a month")
    side = war.side_of(PLAYER_ORG_ID)
    assert side is not None
    war = war.with_spending(side, action.monthly_cents)
    item = log_item(state.turn, "war_spending_set", war.id, spending_cents=action.monthly_cents)
    return state.with_sub(state.sub(Conflict).put_war(war)), (item,)


def _ended(state: CoreState, war: War, reason: str) -> LogItem:
    return log_item(
        state.turn, "war_ended", war.id, reason=reason,
        attacker=org_name(state, war.attacker), defender=org_name(state, war.defender),
    )  # fmt: skip


def _once_a_month(state: CoreState, war_id: int) -> CoreState:
    """PL-M15: a truce is proposed by word once a month in each war, so asking again for a new
    draw is not a way to one (ADR PL-0023 section 6)."""
    sitdowns = state.sub(Sitdowns)
    asked = sitdowns.proposed_wars if sitdowns.proposed_turn == state.turn else ()
    if sitdowns.proposed_in(war_id, state.turn):
        raise ConflictRuleError("a truce has already been proposed in this war this month")
    wars = tuple(sorted((*asked, war_id)))
    return state.with_sub(replace(sitdowns, proposed_turn=state.turn, proposed_wars=wars))


def propose_truce(
    state: CoreState, action: ConflictAction, data: GameData, rng: RngFactory, seq: int
) -> Outcome:
    assert isinstance(action, ProposeTruce)
    war = player_war(state, action.war_id)
    rival = war.other(PLAYER_ORG_ID)
    state = _once_a_month(state, war.id)
    chance = truce_chance_bp(state, data, war, rival)
    u = float(war_gen(rng, state.turn, war.id, TRUCE_KEY, seq).random())
    if u * BP < chance:
        state = end_war(state, data, war.id, TRUCE)
        return state, (_ended(state, war, TRUCE),)
    item = log_item(state.turn, "war_truce_refused", war.id, rival=org_name(state, rival))
    return state, (item,)


def answer_truce(
    state: CoreState, action: ConflictAction, data: GameData, rng: RngFactory, seq: int
) -> Outcome:
    assert isinstance(action, AnswerTruce)
    war = player_war(state, action.war_id)
    conflict = state.sub(Conflict)
    if not any(o.war_id == war.id for o in conflict.offers):
        raise ConflictRuleError(f"no truce offer is pending in war {war.id}")
    if action.accept:
        state = end_war(state, data, war.id, TRUCE)
        return state, (_ended(state, war, TRUCE),)
    conflict = replace(conflict, offers=tuple(o for o in conflict.offers if o.war_id != war.id))
    item = log_item(state.turn, "war_truce_declined", war.id)
    return state.with_sub(conflict), (item,)


def propose_alliance(
    state: CoreState, action: ConflictAction, data: GameData, rng: RngFactory, seq: int
) -> Outcome:
    assert isinstance(action, ProposeAlliance)
    rival = state.sub(Rivals).rival(action.rival_id)
    if rival is None:
        raise RivalNotFoundError(f"no rival {action.rival_id}")
    why = alliance_refusal(state, data, PLAYER_ORG_ID, rival.id)
    if why is not None:
        raise ConflictRuleError(f"{rival.name}: {REFUSALS[why]}")
    state, _alliance, item = form_alliance(state, data, PLAYER_ORG_ID, rival.id)
    return state, (item,)


def break_alliance_action(
    state: CoreState, action: ConflictAction, data: GameData, rng: RngFactory, seq: int
) -> Outcome:
    assert isinstance(action, BreakAlliance)
    from plaza.sim.council import ensure_council, open_motion
    from plaza.sim.council_state import Council

    alliance = state.sub(Conflict).alliance(action.alliance_id)
    if alliance is None or not alliance.has(PLAYER_ORG_ID):
        raise WarNotFoundError(f"no alliance {action.alliance_id}")
    state = ensure_council(state, data)
    council = state.sub(Council)
    cb = data.balance.council
    if any(m.kind == BREAK_MOTION and m.subject_id == alliance.id for m in council.open_motions()):
        raise ConflictRuleError("the council already has this alliance before it")
    if len(council.seated()) < cb.min_members:  # no council: the leader decides
        state, item = break_alliance(state, data, alliance.id, PLAYER_ORG_ID)
        return state, (item,)
    council, motion = open_motion(
        council, state.turn, BREAK_MOTION, 0, 0,
        data.balance.conflict.alliance.break_threshold_bp, cb, subject_id=alliance.id,
    )  # fmt: skip
    item = inbox_item(
        state.turn, PLAYER_ORG_ID, "alliance_break_proposed", link_kind="motion",
        link_id=motion.id, rival=org_name(state, alliance.partner(PLAYER_ORG_ID)),
    )  # fmt: skip
    return state.with_sub(council), (item,)


def answer_alliance(
    state: CoreState, action: ConflictAction, data: GameData, rng: RngFactory, seq: int
) -> Outcome:
    assert isinstance(action, AnswerAlliance)
    if state.sub(Rivals).rival(action.rival_id) is None:
        raise RivalNotFoundError(f"no rival {action.rival_id}")
    return answer_offer(state, data, action.rival_id, action.accept)


_KINDS: Final[tuple[tuple[str, type[ConflictAction], Handler], ...]] = (
    ("set_war_intensity", SetWarIntensity, set_war_intensity),
    ("set_war_spending", SetWarSpending, set_war_spending),
    ("propose_truce", ProposeTruce, propose_truce),
    ("answer_truce", AnswerTruce, answer_truce),
    ("propose_alliance", ProposeAlliance, propose_alliance),
    ("break_alliance", BreakAlliance, break_alliance_action),
    ("answer_alliance", AnswerAlliance, answer_alliance),  # PL-M14
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
CONFLICT_ACTION_TYPES: Final = tuple(cls for _, cls, _ in _KINDS)


def apply_action(
    state: CoreState, action: ConflictAction, data: GameData, rng: RngFactory, seq: int
) -> Outcome:
    """Apply one action at once, or raise a `SimError` and change nothing."""
    _check_enabled(data)
    return REGISTRY.handler(action)(state, action, data, rng, seq)
