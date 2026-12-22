"""The player's enforcement actions (PL-M5b sub-tasks 9 and 10; TST ADR-0014: immediate
actions): a response to a discovered case, and three ways of dealing with a suspect.

- `respond_case(case_id, response)`: `retain_counsel` at indictment (costs
  `cases.counsel_cents` of dirty cash, posted to `D5470_legal_costs`; the case's odds fall) or
  `plead` at trial (the case ends in a plea, applied in the month's cases phase).
- `reassign_suspect(person_id, unit_id)`: PL-M2's move; what the member can name follows.
- `cut_out(person_id)`: the member's intel stops reaching the agency; they lose part of
  their month to coordination and some morale.
- `expel(person_id)`: the employment ends (`expelled`); an informant's intel stops, and the
  expulsion reveals them with chance `reveal_on_expel_bp` (one uniform on row 27, key
  `(person_id,)`, through `informant_gen`: the member draws nothing more that month).

Each is refused with a domain error and no change when a rule is broken. The log reports
the visible result only; whether a member was an informant is never said unless revealed.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.cases import respond
from simcore.kernel.errors import InvalidCaseError
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.org.actions import add_nudge
from simcore.org.models import OrgState
from simcore.state import CoreState

from plaza.sim.agency_data import BP
from plaza.sim.agency_state import Enforcement
from plaza.sim.books import DIRTY_CASH
from plaza.sim.cases import COUNSEL, PLEAD, kind_of
from plaza.sim.council import entry, name_of
from plaza.sim.data_models import GameData
from plaza.sim.errors import CaseNotFoundError, EnforcementRuleError
from plaza.sim.informants import informant_gen
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply import log_item

LEGAL_COSTS: Final = "D5470_legal_costs"
RESPONSES: Final = (COUNSEL, PLEAD)


@dataclass(frozen=True, slots=True)
class RespondCase:
    case_id: int
    response: str  # retain_counsel or plead
    kind: Literal["respond_case"] = "respond_case"


@dataclass(frozen=True, slots=True)
class ReassignSuspect:
    person_id: int
    unit_id: int | None  # None: directly under the leader
    kind: Literal["reassign_suspect"] = "reassign_suspect"


@dataclass(frozen=True, slots=True)
class CutOut:
    person_id: int
    kind: Literal["cut_out"] = "cut_out"


@dataclass(frozen=True, slots=True)
class Expel:
    person_id: int
    kind: Literal["expel"] = "expel"


type EnforcementAction = RespondCase | ReassignSuspect | CutOut | Expel
type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]
type Handler = Callable[[CoreState, EnforcementAction, GameData, RngFactory, int], Outcome]


def _suspect(state: CoreState, person_id: int) -> None:
    from plaza.sim.cases import arrestable
    from plaza.sim.structure import root_leader

    if not arrestable(state, person_id):
        raise EnforcementRuleError("that person is not an active member")
    if person_id == root_leader(state):
        raise EnforcementRuleError("the leader cannot be dealt with as a suspect")


def respond_case(
    state: CoreState, action: EnforcementAction, data: GameData, _rng: RngFactory, cash: int
) -> Outcome:
    assert isinstance(action, RespondCase)
    enf = state.sub(Enforcement)
    pc = enf.case(action.case_id)
    if pc is None or not pc.discovered:
        raise CaseNotFoundError(f"no discovered case {action.case_id}")
    if action.response not in RESPONSES:
        raise EnforcementRuleError(f"no response {action.response!r}")
    entries: tuple[LedgerEntry, ...] = ()
    if action.response == COUNSEL:
        cost = data.balance.agency.cases.counsel_cents
        if cash < cost:
            raise EnforcementRuleError("not enough dirty cash to retain counsel")
        entries = (entry(state.turn, "Legal costs", LEGAL_COSTS, DIRTY_CASH, cost, None),)
    try:
        case = respond(
            kind_of(state, data, pc.kind, pc.target_id), pc.case, action.response, state.turn
        )
    except InvalidCaseError as exc:
        raise EnforcementRuleError(str(exc)) from exc
    state = state.with_sub(enf.put_case(replace(pc, case=case)))
    item = log_item(state.turn, "case_response", "case", pc.id, response=action.response)
    return state, entries, (item,)


def reassign_suspect(
    state: CoreState, action: EnforcementAction, data: GameData, _rng: RngFactory, _cash: int
) -> Outcome:
    from plaza.sim.org_actions import MoveMember, move_member

    assert isinstance(action, ReassignSuspect)
    _suspect(state, action.person_id)
    state = move_member(state, MoveMember(action.person_id, action.unit_id), data)
    item = log_item(
        state.turn,
        "suspect_reassigned",
        "person",
        action.person_id,
        name=name_of(state, action.person_id),
    )
    return state, (), (item,)


def cut_out(
    state: CoreState, action: EnforcementAction, data: GameData, _rng: RngFactory, _cash: int
) -> Outcome:
    assert isinstance(action, CutOut)
    _suspect(state, action.person_id)
    enf = state.sub(Enforcement)
    if action.person_id in enf.cut_out:
        raise EnforcementRuleError("that member is already cut out")
    enf = replace(enf, cut_out=tuple(sorted((*enf.cut_out, action.person_id))))
    org = add_nudge(
        state.sub(OrgState),
        action.person_id,
        state.turn,
        -data.balance.agency.informants.cut_out_morale,
        "cut out",
    )
    state = state.with_sub(enf).with_sub(org)
    item = log_item(
        state.turn,
        "member_cut_out",
        "person",
        action.person_id,
        name=name_of(state, action.person_id),
    )
    return state, (), (item,)


def expel(
    state: CoreState, action: EnforcementAction, data: GameData, rng: RngFactory, _cash: int
) -> Outcome:
    from plaza.sim.recruitment import commit, holder_of, lose_member
    from plaza.sim.structure import tidy

    assert isinstance(action, Expel)
    _suspect(state, action.person_id)
    pid = action.person_id
    name = name_of(state, pid)
    enf = state.sub(Enforcement)
    revealed = False
    if enf.flipped(pid) and pid not in enf.revealed:
        u = float(informant_gen(rng, state.turn, pid).random())
        revealed = u * BP < data.balance.agency.informants.reveal_on_expel_bp
    h, item = lose_member(holder_of(state), PLAYER_ORG_ID, pid, "expelled")
    state = tidy(commit(state, h))
    enf = replace(
        state.sub(Enforcement),
        cut_out=tuple(p for p in enf.cut_out if p != pid),
        suspicions=tuple(s for s in enf.suspicions if s.person_id != pid),
    )
    logs = [item]
    if revealed:
        enf = replace(enf, revealed=tuple(sorted({*enf.revealed, pid})))
        logs.append(log_item(state.turn, "informant_revealed", "person", pid, name=name))
    return state.with_sub(enf), (), tuple(logs)


# --- the registry --------------------------------------------------------------------------

_KINDS: Final[tuple[tuple[str, type[EnforcementAction], Handler], ...]] = (
    ("respond_case", RespondCase, respond_case),
    ("reassign_suspect", ReassignSuspect, reassign_suspect),
    ("cut_out", CutOut, cut_out),
    ("expel", Expel, expel),
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
ENFORCEMENT_ACTION_TYPES: Final = tuple(cls for _, cls, _ in _KINDS)


def apply_action(
    state: CoreState, action: EnforcementAction, data: GameData, rng: RngFactory, cash: int
) -> Outcome:
    """Apply one action at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data, rng, cash)
