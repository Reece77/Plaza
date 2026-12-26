"""What the leader sees of sit-downs (PL-M15; ADR PL-0023 section 7). Views only (SC-0008): the
bar, the patience, the chances, the goodwill and sim-core's draws stay in the engine. The mood
is a word read only from the player's own refused asks and presses, and an answer is one of
three phrases; no number, chance or range is shown.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from simcore.kernel.calendar import format_turn
from simcore.kernel.hidden import view
from simcore.state import CoreState
from simcore.talks.config import NEUTRAL

from plaza.sim.council import name_of
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.leader.actions import life_now
from plaza.sim.sitdowns.config import COMMON_GROUND, HUNDREDTHS, MOVES
from plaza.sim.sitdowns.state import (
    AGREED,
    COUNCIL,
    NO_STEP,
    PRODUCER,
    SUPPLIER,
    TOLL,
    TRUCE,
    WALKED,
    Result,
    Sitdown,
    Sitdowns,
    Term,
)
from plaza.sim.sitdowns.table import Counterpart, counterparts, months_text, not_yet, refusal
from plaza.sim.supply_state import Supply

ABOUT_LABELS: Final = {
    TRUCE: "A truce",
    SUPPLIER: "A supplier's price",
    PRODUCER: "A producer's price",
    TOLL: "A toll on our cargo",
    COUNCIL: "A council vote",
}
MOTIONS: Final = {
    "tribute": "the tribute motion",
    "expansion": "the expansion motion",
    "remove_leader": "the motion to remove the leader",
    "break_alliance": "the motion to break an alliance",
}
TOPIC_LINES: Final = {
    "standing": "{name} wants to know where they stand with us.",
    "terms": "{name} wants to go over the terms.",
    "doubt": "{name} doubts that an agreement would hold.",
    "interest": "{name} asks what is in it for them.",
}
MOVE_LABELS: Final = {
    "respect": "Show respect",
    "reason": "Give a reason",
    "reassure": "Reassure",
    "common_ground": "Point to common ground",
    "press": "Press",
    NEUTRAL: "Say nothing more",
}
ANSWERS: Final = {
    "none": "",
    "agreed": "They would agree to that.",
    "short": "Not that far.",
    "far": "Far from it.",
}
# By the patience the player's own refused asks and presses have taken so far.
MOODS: Final = ("At ease", "Less patient", "Losing patience")


@dataclass(frozen=True, slots=True)
class StepView:
    index: int
    label: str
    standing: bool
    can_ask: bool  # above the standing step


@dataclass(frozen=True, slots=True)
class MoveView:
    key: str
    label: str
    available: bool


@dataclass(frozen=True, slots=True)
class FactView:
    index: int
    text: str
    named: bool


@dataclass(frozen=True, slots=True)
class RoundView:
    topic: str
    moves: tuple[str, ...]
    asked: str
    answer: str


@view(source=Sitdown)
@dataclass(frozen=True, slots=True)
class SitDownView:
    id: int
    about: str
    about_label: str
    name: str
    subject: str  # the motion of a council vote, else empty
    round_no: int
    rounds_in_all: int
    topic: str
    moves_a_round: int
    moves: tuple[MoveView, ...]
    facts: tuple[FactView, ...]
    steps: tuple[StepView, ...]
    mood: str
    rounds: tuple[RoundView, ...]


@dataclass(frozen=True, slots=True)
class CounterpartView:
    about: str
    about_label: str
    subject_id: int
    member_id: int
    name: str
    subject: str
    energy: int
    open: bool
    why_not: str


@dataclass(frozen=True, slots=True)
class TermView:
    about: str
    about_label: str
    name: str
    subject: str
    text: str
    from_label: str
    until_label: str  # empty: until the vote


@dataclass(frozen=True, slots=True)
class ResultView:
    id: int
    about: str
    about_label: str
    name: str
    date_label: str
    rounds: int
    end: str
    text: str


@dataclass(frozen=True, slots=True)
class SitdownsView:
    current: SitDownView | None
    counterparts: tuple[CounterpartView, ...]
    terms: tuple[TermView, ...]
    results: tuple[ResultView, ...]  # newest first
    energy_left: int
    wait_months: int
    walkout_wait_months: int


def step_text(about: str, value: int) -> str:
    """A step in the player's words."""
    if about == TRUCE:
        return f"A truce of {value} months"
    if about == COUNCIL:
        return f"Support of +{value / HUNDREDTHS:.2f} in the vote"
    return f"{value / HUNDREDTHS:g}% off the {'toll' if about == TOLL else 'price'}"


def result_text(r: Result) -> str:
    if r.end == AGREED:
        return f"Agreed: {_lower(step_text(r.about, r.value))}."
    return "They left the table." if r.end == WALKED else "It ended with nothing agreed."


def _lower(text: str) -> str:
    return text[:1].lower() + text[1:]


def subject_text(state: CoreState, about: str, subject_id: int) -> str:
    motion = state.sub(Council).motion(subject_id) if about == COUNCIL else None
    return "" if motion is None else MOTIONS.get(motion.kind, "a motion")


def mood_of(data: GameData, s: Sitdown) -> str:
    """From what the player did and was told alone: never from the patience left."""
    bal = data.balance.sitdowns
    costs = {"short": bal.refused_cost, "far": bal.far_cost}
    spent = sum(
        costs.get(r.answer, 0) + (bal.press_cost if "press" in r.moves else 0) for r in s.rounds
    )
    return MOODS[min(spent, len(MOODS) - 1)]


def current_view(state: CoreState, data: GameData, s: Sitdown) -> SitDownView:
    bal = data.balance.sitdowns
    prompt = s.talk.next_prompt
    assert prompt is not None  # a sit-down ends with its last round
    labels = [step_text(s.about, v) for v in bal.table(s.about).values]
    shown = tuple(FactView(i, text, i in s.cited) for i, text in enumerate(prompt.facts))
    can = {
        "reason": any(not f.named for f in shown),
        COMMON_GROUND: COMMON_GROUND in s.talk.flags,
    }
    return SitDownView(
        id=s.id,
        about=s.about,
        about_label=ABOUT_LABELS[s.about],
        name=s.name,
        subject=subject_text(state, s.about, s.subject_id),
        round_no=len(s.rounds) + 1,
        rounds_in_all=len(s.talk.prompts),
        topic=TOPIC_LINES[prompt.topic].format(name=s.name),
        moves_a_round=bal.talks.max_moves,
        moves=tuple(MoveView(m, MOVE_LABELS[m], can.get(m, True)) for m in MOVES if m != NEUTRAL),
        facts=shown,
        steps=tuple(
            StepView(i, label, i == s.agreed, i > s.agreed) for i, label in enumerate(labels)
        ),
        mood=mood_of(data, s),
        rounds=tuple(
            RoundView(
                topic=TOPIC_LINES[r.topic].format(name=s.name),
                moves=tuple(MOVE_LABELS[m] for m in r.moves),
                asked="" if r.ask == NO_STEP else labels[r.ask],
                answer=ANSWERS[r.answer],
            )
            for r in s.rounds
        ),
    )


def _energy(data: GameData, about: str) -> int:
    return data.balance.leader.energy.sitdown if about == COUNCIL else data.balance.sitdowns.energy


def _ordered(state: CoreState, c: Counterpart) -> str:
    supplier = state.sub(Supply).supplier(c.subject_id) if c.about == SUPPLIER else None
    if supplier is None or not supplier.months_ordered:
        return ""
    return f"ordered from in {months_text(supplier.months_ordered)}"


def _counterpart(state: CoreState, data: GameData, c: Counterpart, left: int) -> CounterpartView:
    why = refusal(state, data, c)
    wait = state.sub(Sitdowns).wait(c.who, c.target_id)
    if why == not_yet(c):
        why = f"will sit down again from {format_turn(wait, state.meta.start_ym)}"
    if why is None and left < _energy(data, c.about):
        why = "the leader has too little energy left this month"
    return CounterpartView(
        about=c.about,
        about_label=ABOUT_LABELS[c.about],
        subject_id=c.subject_id,
        member_id=c.member_id,
        name=c.name,
        subject=_ordered(state, c) or subject_text(state, c.about, c.subject_id),
        energy=_energy(data, c.about),
        open=why is None,
        why_not=why or "",
    )


def _term_name(state: CoreState, t: Term) -> str:
    if t.about == COUNCIL:
        return name_of(state, t.member_id)
    key = (t.about, t.subject_id)
    named = [r.name for r in state.sub(Sitdowns).results if (r.about, r.subject_id) == key]
    return named[-1] if named else ""


def sitdowns_view(state: CoreState, data: GameData) -> SitdownsView:
    sitdowns, ym0 = state.sub(Sitdowns), state.meta.start_ym
    bal = data.balance.sitdowns
    _state, life = life_now(state, data)
    s = sitdowns.current
    return SitdownsView(
        current=None if s is None else current_view(state, data, s),
        counterparts=tuple(
            _counterpart(state, data, c, life.energy_left) for c in counterparts(state, data)
        ),
        terms=tuple(
            TermView(
                about=t.about,
                about_label=ABOUT_LABELS[t.about],
                name=_term_name(state, t),
                subject=subject_text(state, t.about, t.subject_id),
                text=step_text(t.about, t.value),
                from_label=format_turn(t.from_turn, ym0),
                until_label="" if t.about == COUNCIL else format_turn(t.until_turn, ym0),
            )
            for t in sitdowns.terms
            if t.until_turn >= state.turn
        ),
        results=tuple(
            ResultView(
                id=r.id,
                about=r.about,
                about_label=ABOUT_LABELS[r.about],
                name=r.name,
                date_label=format_turn(r.turn, ym0),
                rounds=r.rounds,
                end=r.end,
                text=result_text(r),
            )
            for r in reversed(sitdowns.results)
        ),
        energy_left=life.energy_left,
        wait_months=bal.wait_months,
        walkout_wait_months=bal.walkout_wait_months,
    )
