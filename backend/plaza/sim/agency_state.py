"""The agency's and the cases' sub-states (PL-M5b; ADR PL-0006). Rules live in
`plaza.sim.agency`, `plaza.sim.cases` and `plaza.sim.informants`; these modules only hold the
records, so `plaza.sim.state` can register them without importing the rules.

Hidden values (SC-0008): the budget, pressure, capability points, the year's utilities and
their terms, a case's true odds and intel, who has flipped, and every suspicion's hidden
centre. Views read bands, levels, shares and the shown ranges only.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.cases import Case
from simcore.kernel.hidden import hidden_field

NEVER: Final = -1  # tunable-exempt: a turn field that has not happened
NONE: Final = 0  # tunable-exempt: attention none
WATCHED: Final = 1  # tunable-exempt: attention at or above the warn line
TARGETED: Final = 2  # tunable-exempt: attention at or above the open line
# PL-M13: the designation era (from the January 2025 order) keeps the extradition era's rules;
# its name is a label on the agency screen (brief question 8).
EXTRADITION_ERAS: Final = frozenset({"extradition", "designation"})


@dataclass(frozen=True, slots=True)
class CapabilityState:
    """One capability: its research points (hidden) and its level 0-5 (shown)."""

    key: str
    level: int = 0
    points: int = hidden_field(default=0)


@dataclass(frozen=True, slots=True)
class TargetRow:
    """One candidate of the year's target table (sub-task 4): its utility and terms are
    hidden; its attention (none, watched, targeted) is shown with Explain by band."""

    kind: str
    target_id: int
    attention: int = NONE
    case_id: int | None = None  # the case it opened this December
    utility_bp: int = hidden_field(default=0)
    terms: tuple[tuple[str, int], ...] = hidden_field(default=())  # (term, value 0-10,000)


@dataclass(frozen=True, slots=True)
class AppliedShock:
    shock_id: str
    turn: int


@dataclass(frozen=True, slots=True)
class AgencyState:
    """The agency (one in v1): budget in hundredths of the index (2006 = 10,000), pressure in
    basis points, priority levels by product (0-10,000 bp each, independent: PL-M7c),
    capabilities, shocks applied, the era, and the year's target table."""

    agency_id: int = 1
    budget_c: int = hidden_field(default=0)
    budget_prev_c: int = hidden_field(default=0)
    pressure_bp: int = hidden_field(default=0)
    pressure_prev_bp: int = hidden_field(default=0)
    priorities: tuple[tuple[str, int], ...] = ()
    capabilities: tuple[CapabilityState, ...] = ()
    shocks: tuple[AppliedShock, ...] = ()
    era: str = ""
    targets: tuple[TargetRow, ...] = ()
    targets_year: int = 0
    last_turn: int = NEVER
    started: bool = False

    def capability(self, key: str) -> CapabilityState:
        return next((c for c in self.capabilities if c.key == key), CapabilityState(key))

    def level(self, key: str) -> int:
        return self.capability(key).level

    def priority(self, product: str) -> int:
        return next((w for p, w in self.priorities if p == product), 0)

    def target(self, kind: str, target_id: int) -> TargetRow | None:
        return next((t for t in self.targets if t.kind == kind and t.target_id == target_id), None)

    def applied(self, shock_id: str) -> bool:
        return any(s.shock_id == shock_id for s in self.shocks)


@dataclass(frozen=True, slots=True)
class PlazaCase:
    """A case: sim-core's `Case` (its true odds hidden) and Plaza's own fields. `case.subject_id`
    is the target's id and `case.kind` the target's kind (organisation, person, site, route,
    front)."""

    case: Case
    discovered_turn: int = NEVER
    action_turn: int = NEVER
    leader_named: bool = False
    applied: bool = False  # its closing outcome has been applied
    arrested: tuple[int, ...] = ()  # members this case arrested, ascending
    fed_by: tuple[int, ...] = hidden_field(default=())  # informants who fed it, ascending

    @property
    def id(self) -> int:
        return self.case.id

    @property
    def kind(self) -> str:
        return self.case.kind

    @property
    def target_id(self) -> int:
        return self.case.subject_id

    @property
    def open(self) -> bool:
        return self.case.open

    @property
    def discovered(self) -> bool:
        return self.discovered_turn != NEVER


@dataclass(frozen=True, slots=True)
class Intel:
    """What informants and informing rivals have given the agency on one target (hidden; capped
    at `intel_max_bp` and fading by `intel_decay_bp` a month, PL-M10)."""

    kind: str
    target_id: int
    bp: int = hidden_field(default=0)


@dataclass(frozen=True, slots=True)
class Informant:
    """A member the agency has flipped: a hidden fact until an event reveals it."""

    person_id: int
    flipped_turn: int = hidden_field(default=NEVER)


@dataclass(frozen=True, slots=True)
class Suspicion:
    """The latest suspicion reading on a member: a range of steps 0-4 (none to grave)."""

    person_id: int
    turn: int
    low: int
    high: int


@dataclass(frozen=True, slots=True)
class Hold:
    """Something held until a turn: a raided site's pause, a route's interdiction."""

    target_id: int
    until_turn: int


@dataclass(frozen=True, slots=True)
class Enforcement:
    """Cases, informants, suspicions and the leader's custody."""

    cases: tuple[PlazaCase, ...] = ()
    next_case_id: int = 1
    intel: tuple[Intel, ...] = ()  # sorted by (kind, id)
    informants: tuple[Informant, ...] = hidden_field(default=())  # sorted by person id
    revealed: tuple[int, ...] = ()  # informants an event has revealed, ascending
    suspicions: tuple[Suspicion, ...] = ()  # sorted by person id
    cut_out: tuple[int, ...] = ()  # members cut out of the loop, ascending
    paused_sites: tuple[Hold, ...] = ()  # sorted by site id
    interdicted: tuple[Hold, ...] = ()  # sorted by route id
    custody_case: int | None = None  # the case holding the leader in custody
    custody_since: int = NEVER
    started: bool = False

    def case(self, case_id: int) -> PlazaCase | None:
        return next((c for c in self.cases if c.id == case_id), None)

    def put_case(self, case: PlazaCase) -> Enforcement:
        rest = [c for c in self.cases if c.id != case.id]
        rest.append(case)
        return replace(self, cases=tuple(sorted(rest, key=lambda c: c.id)))

    def open_cases(self) -> tuple[PlazaCase, ...]:
        return tuple(c for c in self.cases if c.open)

    def open_on(self, kind: str, target_id: int) -> PlazaCase | None:
        return next(
            (c for c in self.cases if c.open and c.kind == kind and c.target_id == target_id),
            None,
        )

    def intel_on(self, kind: str, target_id: int) -> int:
        return next((i.bp for i in self.intel if i.kind == kind and i.target_id == target_id), 0)

    def put_intel(self, kind: str, target_id: int, bp: int) -> Enforcement:
        rest = [i for i in self.intel if not (i.kind == kind and i.target_id == target_id)]
        rest.append(Intel(kind, target_id, bp))
        return replace(self, intel=tuple(sorted(rest, key=lambda i: (i.kind, i.target_id))))

    def flipped(self, person_id: int) -> bool:
        return any(i.person_id == person_id for i in self.informants)

    def suspicion(self, person_id: int) -> Suspicion | None:
        return next((s for s in self.suspicions if s.person_id == person_id), None)

    def paused(self, site_id: int, turn: int) -> bool:
        return any(h.target_id == site_id and h.until_turn >= turn for h in self.paused_sites)

    def interdicted_route(self, route_id: int, turn: int) -> bool:
        return any(h.target_id == route_id and h.until_turn >= turn for h in self.interdicted)

    @property
    def in_custody(self) -> bool:
        return self.custody_case is not None
