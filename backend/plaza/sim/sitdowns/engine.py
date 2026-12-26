"""The sit-down engine (PL-M15; ADR PL-0023 sections 2 to 4). Pure.

**Opening** takes the leader's energy and draws once on row 61 `sitdown`, key (what it is about,
subject, member): sim-core's opening draws (rounds, then receptiveness), then the counterpart's
bar and patience. The key holds no sequence number, so reopening in the same month meets the
same counterpart.

**The zone** is every step whose chance, plus the goodwill earned so far, is above the bar. The
bar is a uniform draw, so with nothing said a step is accepted exactly as often as its chance.

**A round** plays up to `talks.max_moves` moves, scored by sim-core, then answers the step asked
for, if any. A refused ask and a `press` take patience; at 0 the counterpart leaves, and nothing
is agreed. An agreed step stands and may be improved on.

**Ending** applies the standing step: a truce ends the war, any other term starts to run. The
counterpart then waits. A sit-down still open when the month is played ends the same way.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

import numpy as np
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState
from simcore.talks import engine as talks
from simcore.talks.config import NEUTRAL
from simcore.talks.models import Move, Prompt
from simcore.talks.opening import draw_count, open_talk, skill_factor, trait_factors

from plaza.sim.conflict import end_war, org_name
from plaza.sim.conflict import log_item as war_item
from plaza.sim.conflict_state import TRUCE as BY_TRUCE
from plaza.sim.conflict_state import Conflict
from plaza.sim.council import ensure_council
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.errors import SitdownRuleError
from plaza.sim.leader.actions import life_now, put_life, spend
from plaza.sim.members import Members
from plaza.sim.rivals_state import Rivals
from plaza.sim.sitdowns.config import (
    BP,
    COMMON_GROUND,
    GOODWILL,
    MOVES,
    TALK,
    TOPICS,
    SitdownsBalance,
)
from plaza.sim.sitdowns.state import (
    AGREED,
    CLOSED,
    COUNCIL,
    NO_STEP,
    PRODUCER,
    TOLL,
    TRUCE,
    WALKED,
    AnswerWord,
    EndWord,
    Result,
    Round,
    Sitdown,
    Sitdowns,
    Term,
    Wait,
)
from plaza.sim.sitdowns.table import (
    Counterpart,
    chances,
    code,
    common_ground,
    counterpart,
    facts,
    refusal,
    traits,
    war_with,
)
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person
from plaza.sim.supply import log_item

COUNCIL_MONTHS: Final = 12  # tunable-exempt: longer than any motion stays open
type Out = tuple[CoreState, tuple[LogItem, ...]]


def sitdown_gen(rng: RngFactory, turn: int, *key: int) -> np.random.Generator:
    """The one call site of row 61."""
    return rng.stream(turn, "sitdown", *key)


# --- opening --------------------------------------------------------------------------------------


def prompts(state: CoreState, data: GameData, c: Counterpart) -> tuple[Prompt, ...]:
    """One prompt a topic, starting from a topic that turns with the month and the counterpart.
    The words are the view's (`plaza.sim.sitdowns.views`)."""
    start = (state.turn + c.target_id) % len(TOPICS)
    order = TOPICS[start:] + TOPICS[:start]
    shown = facts(state, data, c)
    return tuple(Prompt(i, topic, topic, "", shown) for i, topic in enumerate(order))


def open_sitdown(
    state: CoreState,
    data: GameData,
    rng: RngFactory,
    about: str,
    subject_id: int,
    member_id: int = 0,
) -> Out:
    bal = data.balance.sitdowns
    if about == COUNCIL:
        state = ensure_council(state, data)
    c = counterpart(state, data, about, subject_id, member_id)
    if c is None:
        raise SitdownRuleError("there is no one to sit down with over that now")
    why = refusal(state, data, c)
    if why is not None:
        raise SitdownRuleError(why)
    state, life = life_now(state, data)
    energy = data.balance.leader.energy.sitdown if about == COUNCIL else bal.energy
    state = put_life(state, spend(life, energy, "A sit-down"))
    person = state.sub(Members).person(player_person(state))
    skills = {} if person is None else dict(person.skills.items)
    kind = bal.talks.kinds[TALK]
    gen = sitdown_gen(rng, state.turn, code(about), subject_id, member_id)
    talk = open_talk(
        gen,
        bal.talks,
        TALK,
        (code(about), subject_id, member_id),
        state.turn,
        prompts(state, data, c),
        skill_factor(skills, bal.speaker, bal.talks.skill),
        traits=trait_factors(traits(state, data, c), kind.trait_weights, bal.talks.trait_band),
        flags=(COMMON_GROUND,) if common_ground(state, data, c) else (),
    )
    bar = int(float(gen.random()) * BP)
    patience = draw_count(gen, bal.patience)
    sitdowns = state.sub(Sitdowns)
    s = Sitdown(
        id=sitdowns.next_id,
        about=about,
        subject_id=subject_id,
        member_id=member_id,
        name=c.name,
        opened_turn=state.turn,
        talk=talk,
        bar_bp=bar,
        patience=patience,
        chances_bp=chances(state, data, c),
    )
    if about == COUNCIL:  # PL-M6's limit a meeting, which PL-M5a's heat reads
        council = state.sub(Council)
        state = state.with_sub(replace(council, sitdowns_used=council.sitdowns_used + 1))
    state = state.with_sub(replace(sitdowns, current=s, next_id=s.id + 1))
    return state, (log_item(state.turn, "sitdown_opened", "sitdown", s.id, name=s.name),)


# --- a round --------------------------------------------------------------------------------------


def goodwill_bp(s: Sitdown, bal: SitdownsBalance) -> int:
    """HIDDEN: what the rounds so far have earned or lost, within sim-core's step."""
    return round(talks.outcome(s.talk, bal.talks).value(GOODWILL))


def zone_top(s: Sitdown, bal: SitdownsBalance) -> int:
    """HIDDEN: the largest step the counterpart accepts now (`NO_STEP`: none)."""
    good = goodwill_bp(s, bal)
    inside = [i for i, chance in enumerate(s.chances_bp) if chance + good > s.bar_bp]
    return max(inside, default=NO_STEP)


def _checked_moves(s: Sitdown, moves: tuple[str, ...], fact: int | None, limit: int) -> None:
    prompt = s.talk.next_prompt
    assert prompt is not None
    if len(moves) > limit or len(set(moves)) != len(moves):
        raise SitdownRuleError(f"a round takes up to {limit} different moves")
    unknown = [m for m in moves if m not in MOVES]
    if unknown:
        raise SitdownRuleError(f"no move {unknown[0]!r}")
    if COMMON_GROUND in moves and COMMON_GROUND not in s.talk.flags:
        raise SitdownRuleError("there is no common ground to point to")
    if "reason" in moves:
        if fact is None or not 0 <= fact < len(prompt.facts):
            raise SitdownRuleError("a reason names one of the facts")
        if fact in s.cited:
            raise SitdownRuleError("that fact has already been named")


def current(state: CoreState) -> Sitdown:
    s = state.sub(Sitdowns).current
    if s is None:
        raise SitdownRuleError("the leader is not in a sit-down")
    return s


def play_round(
    state: CoreState,
    data: GameData,
    moves: tuple[str, ...],
    fact: int | None = None,
    ask: int | None = None,
) -> Out:
    bal = data.balance.sitdowns
    s = current(state)
    prompt = s.talk.next_prompt
    assert prompt is not None  # a sit-down ends with its last round
    _checked_moves(s, moves, fact, bal.talks.max_moves)
    step = NO_STEP if ask is None else ask
    if step != NO_STEP and not s.agreed < step < len(s.chances_bp):
        raise SitdownRuleError("ask for a listed step above the one already agreed")
    claimed = tuple(Move(m, fact if m == "reason" else None) for m in moves) or (Move(NEUTRAL),)
    played = tuple(m.kind for m in claimed)
    cited = (*s.cited, fact) if "reason" in moves and fact is not None else s.cited
    s = replace(s, talk=talks.play(s.talk, claimed, bal.talks), cited=cited)
    patience = s.patience - (bal.press_cost if "press" in moves else 0)
    answer: AnswerWord = "none"
    if patience > 0 and step != NO_STEP:
        top = zone_top(s, bal)
        if step <= top:
            answer, s = "agreed", replace(s, agreed=step)
        elif step == top + 1:
            answer, patience = "short", patience - bal.refused_cost
        else:
            answer, patience = "far", patience - bal.far_cost
    s = replace(
        s, patience=max(0, patience), rounds=(*s.rounds, Round(prompt.topic, played, step, answer))
    )
    if s.patience == 0:
        return end(state, data, s, WALKED)
    if s.talk.next_prompt is None:
        return end(state, data, s, CLOSED if s.agreed == NO_STEP else AGREED)
    return state.with_sub(replace(state.sub(Sitdowns), current=s)), ()


def close(state: CoreState, data: GameData) -> Out:
    """The player ends the sit-down on what stands."""
    s = current(state)
    return end(state, data, s, CLOSED if s.agreed == NO_STEP else AGREED)


# --- ending ---------------------------------------------------------------------------------------


def _agree(state: CoreState, data: GameData, s: Sitdown) -> tuple[CoreState, tuple[LogItem, ...]]:
    """The standing step's effect."""
    table = data.balance.sitdowns.table(s.about)
    value = table.values[s.agreed]
    if s.about == TRUCE:
        war = war_with(state, s.subject_id)
        assert war is not None  # `end` checked it
        state = end_war(state, data, war.id, BY_TRUCE, months=value)
        item = war_item(
            state.turn, "war_ended", war.id, reason=BY_TRUCE,
            attacker=org_name(state, war.attacker), defender=org_name(state, war.defender),
        )  # fmt: skip
        return state, (item,)
    first = state.turn + 1 if s.about == PRODUCER else state.turn  # a producer's next offer
    months = table.months or COUNCIL_MONTHS
    term = Term(
        s.about, s.subject_id, s.member_id, s.agreed, value, first, first + months - 1
    )  # fmt: skip
    return state.with_sub(state.sub(Sitdowns).put_term(term)), ()


def _overtaken(state: CoreState, s: Sitdown) -> bool:
    """The month moved on under the sit-down: the war it was over ended, or began."""
    if s.about == TRUCE:
        return war_with(state, s.subject_id) is None
    return s.about == TOLL and war_with(state, s.subject_id) is not None


def _left(state: CoreState, data: GameData, s: Sitdown) -> CoreState:
    """A rival that leaves thinks less of the player, and withdraws an offer of truce."""
    if s.about not in (TRUCE, TOLL):
        return state
    rivals = state.sub(Rivals)
    rival = rivals.rival(s.subject_id)
    if rival is not None:
        lower = rival.relation(PLAYER_ORG_ID) - data.balance.sitdowns.walkout_relation
        state = state.with_sub(rivals.put(rival.with_relation(PLAYER_ORG_ID, lower)))
    war, conflict = war_with(state, s.subject_id), state.sub(Conflict)
    if war is not None and any(o.war_id == war.id for o in conflict.offers):
        kept = tuple(o for o in conflict.offers if o.war_id != war.id)
        state = state.with_sub(replace(conflict, offers=kept))
    return state


WHO: Final = {TRUCE: "rival", TOLL: "rival", COUNCIL: "member"}  # else the kind's own name


def end(state: CoreState, data: GameData, s: Sitdown, how: EndWord) -> Out:
    bal = data.balance.sitdowns
    if how == AGREED and _overtaken(state, s):
        how = CLOSED
    if how != AGREED:
        s = replace(s, agreed=NO_STEP)
    logs: tuple[LogItem, ...] = ()
    if how == AGREED:
        state, logs = _agree(state, data, s)
    elif how == WALKED:
        state = _left(state, data, s)
    value = bal.table(s.about).values[s.agreed] if how == AGREED else 0
    months = bal.walkout_wait_months if how == WALKED else bal.wait_months
    target = s.member_id if s.about == COUNCIL else s.subject_id
    result = Result(
        s.id, s.about, s.subject_id, s.member_id, s.name, state.turn, len(s.rounds), how,
        s.agreed, value,
    )  # fmt: skip
    sitdowns = state.sub(Sitdowns).put_wait(
        Wait(WHO.get(s.about, s.about), target, state.turn + months)
    )
    results = (*sitdowns.results, result)[-bal.results_kept :]
    state = state.with_sub(replace(sitdowns, current=None, results=results))
    item = log_item(
        state.turn, f"sitdown_{how}", "sitdown", s.id, name=s.name, about=s.about, value=value
    )
    return state, (*logs, item)


# --- the month ------------------------------------------------------------------------------------


def _over(state: CoreState, t: Term) -> bool:
    if state.turn > t.until_turn:
        return True
    if t.about == COUNCIL:
        motion = state.sub(Council).motion(t.subject_id)
        return motion is None or motion.status != "open"
    if t.about == TOLL:
        rival = state.sub(Rivals).rival(t.subject_id)
        return rival is None or not rival.active
    return False


def _term_name(state: CoreState, t: Term) -> str:
    named = [r.name for r in state.sub(Sitdowns).results if _same(r, t)]
    return named[-1] if named else org_name(state, t.subject_id)


def _same(r: Result, t: Term) -> bool:
    return (r.about, r.subject_id, r.member_id) == (t.about, t.subject_id, t.member_id)


def sitdowns_month(state: CoreState, data: GameData) -> Out:
    """The month's first step: a sit-down left open ends on what stands, terms that have run out
    are dropped, and waits that are over are forgotten. Nothing held: nothing happens."""
    logs: tuple[LogItem, ...] = ()
    if state.sub(Sitdowns).current is not None:
        state, logs = close(state, data)
    sitdowns = state.sub(Sitdowns)
    done = [t for t in sitdowns.terms if _over(state, t)]
    waits = tuple(w for w in sitdowns.waits if w.until_turn > state.turn)
    if not done and len(waits) == len(sitdowns.waits):
        return state, logs
    ended = tuple(
        log_item(state.turn, "sitdown_term_ended", "sitdown", 0,
                 name=_term_name(state, t), about=t.about)
        for t in done
        if t.about != COUNCIL
    )  # fmt: skip
    kept = tuple(t for t in sitdowns.terms if t not in done)
    return state.with_sub(replace(sitdowns, terms=kept, waits=waits)), (*logs, *ended)
