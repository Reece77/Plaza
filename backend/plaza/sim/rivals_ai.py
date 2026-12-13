"""Rivals' December decisions (PL-M7a sub-tasks 5, 8, 9 and 11; PT's `rivals/decisions.py`
pattern, CHANGED; brief questions 5, 6, 9 and 11).

Each December every active rival scores its actions on its own generator (the month's,
after its output noise): `U(a) = need(a) x weight(personality, a) x difficulty x era + noise`,
one normal per action in `ACTIONS` order, drawn whether or not the action is available, so
no draw moves when another rival's state changes. Cooldowns are respected. The best action
with U > 0 runs; the second too when its U reaches `second_action_min`. An action that
commits the organisation (`expand`) is first put to the rival's own council with sim-core's
`tally`: each figure's ballot noise on `council_vote`, keyed (motion id, figure id), with
motion ids in their own range (from 1,000,000), so the player's motions' draws never move. A
failed motion drops the action.

Needs read what the player can also see (holdings, adjacency, bands, visible pay) and the
rival's own hidden values; never the player's hidden values. The answer to a poaching
approach is the engine's (core row 19 `poach`, key `(person_id,)`) and reads the member's
hidden traits, as PL-M1b's desertion does.

Every decision is a World news line: outcomes only (ADR PL-0008).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

import numpy as np
from simcore.governance import Member, Motion, ballot_noise, tally
from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.conflict_state import Conflict
from plaza.sim.data_models import GameData
from plaza.sim.holders import claimant_of, holder_of
from plaza.sim.rivals_data import ACTIONS, BP, COUNCIL_ACTIONS, WAR_ACTIONS
from plaza.sim.rivals_gen import COUNCIL_THRESHOLD_BP
from plaza.sim.rivals_holdings import BANDS, strength_band
from plaza.sim.rivals_state import Holding, Rival, RivalMove, Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory_state import UNALIGNED

VOTE_STREAM: Final = "council_vote"
POACH_STREAM: Final = "poach"
MOTION_KIND: Final = "rival_expand"
NEIGHBOUR_PENALTY_BP: Final = 5_000  # tunable-exempt: an expansion beside the player scores less


@dataclass(frozen=True, slots=True)
class Scored:
    action: str
    utility: float
    need: float


def _plaza_name(data: GameData, plaza_id: int) -> str:
    return next(p.name for p in data.plazas.plazas if p.id == plaza_id)


def _neighbours(data: GameData) -> dict[int, tuple[int, ...]]:
    ids = {p.key: p.id for p in data.plazas.plazas}
    return {ids[k]: tuple(sorted(ids[n] for n in v)) for k, v in data.plazas.neighbours().items()}


def expand_target(state: CoreState, data: GameData, rival: Rival) -> int | None:
    """The best adjacent unaligned, unclaimed plaza: by trade, less where the player is next
    door (weakness of pressure); ties to the lower id."""
    near = _neighbours(data)
    player = _player_plazas(state)
    trade = {p.id: p.trade_bp for p in data.plazas.plazas}
    best: tuple[int, int] | None = None
    for pid in sorted({n for h in rival.holdings for n in near[h.plaza_id]}):
        if holder_of(state, pid) != UNALIGNED or claimant_of(state, pid) != UNALIGNED:
            continue
        score = trade[pid] - (NEIGHBOUR_PENALTY_BP if player & set(near[pid]) else 0)
        if best is None or score > best[0]:
            best = (score, pid)
    return None if best is None else best[1]


def _player_plazas(state: CoreState) -> set[int]:
    from plaza.sim.territory_state import Territory

    return {h.plaza_id for h in state.sub(Territory).holds}


def _org_band(state: CoreState, data: GameData, org_id: int) -> int:
    """An organisation's heat band, 0-4 (low to extreme), on PL-M5a's band lines for every
    organisation alike: a rival reads bands, never the figure."""
    from plaza.sim.heat import band_of
    from plaza.sim.heat_state import Heat

    if org_id == PLAYER_ORG_ID:
        return band_of(data.balance.heat, state.sub(Heat).org_bp)
    rival = state.sub(Rivals).rival(org_id)
    return 0 if rival is None else band_of(data.balance.heat, rival.heat_bp)


def inform_target(state: CoreState, data: GameData, rival: Rival) -> int | None:
    """The hottest other organisation by band, at `inform.min_band` or above; on a tie, the
    one it likes least, then a rival before the player, then the lower id."""
    orgs = [PLAYER_ORG_ID, *(r.id for r in state.sub(Rivals).active() if r.id != rival.id)]
    best = max(
        orgs,
        key=lambda o: (_org_band(state, data, o), -rival.relation(o), o != PLAYER_ORG_ID, -o),
    )
    band = _org_band(state, data, best)
    return best if band >= data.balance.rivals.inform.min_band else None


def needs(
    state: CoreState, data: GameData, rival: Rival, cash: int, costs: int
) -> dict[str, float]:
    ai = data.balance.rivals.ai
    flows = data.balance.rivals.flows
    out = dict.fromkeys(ACTIONS, 0.0)
    if cash >= ai.expand_cash_months * max(costs, 1) and expand_target(state, data, rival):
        out["expand"] = ai.expand_need
    want = flows.target_members_per_plaza * max(len(rival.held_ids()), 1)
    if rival.members < want and _poachable(state):
        out["poach"] = ai.poach_need * (want - rival.members) / want
    target = inform_target(state, data, rival)
    if target is not None:
        out["inform"] = ai.inform_need * _org_band(state, data, target) / 4
    if rival.heat_bp > ai.quiet_line_bp:
        out["go_quiet"] = 1.0
    if cash >= ai.launder_cash_months * max(costs, 1):
        out["launder"] = ai.launder_need
    war = data.balance.conflict
    if war.enabled:  # PL-M7b
        if cash >= war.ai.contest_cash_months * max(costs, 1) and contest_target(
            state, data, rival
        ):
            out["contest"] = war.ai.contest_need
        if ally_target(state, data, rival) is not None:
            out["ally"] = war.ai.ally_need
    return out


def contest_target(state: CoreState, data: GameData, rival: Rival) -> tuple[int, int] | None:
    """PL-M7b: the best plaza next to one the rival holds, held by the player or another
    rival it may attack and not already fought over, as (plaza, holder): by its weakness
    (`BP` less its control, and the rival's share of the members who would fight there), its
    trade and the rival's dislike of the holder, times `toward_player_bp` when the holder is
    the player; ties to the lower id. The player's control is shown to the player; a rival's
    is engine-internal."""
    from plaza.sim.conflict import may_attack, rival_committed, working_members
    from plaza.sim.territory_state import Territory

    terms = data.balance.conflict
    pers = data.rivals.personality(rival.personality)

    near = _neighbours(data)
    trade = {p.id: p.trade_bp for p in data.plazas.plazas}
    fought = state.sub(Conflict).contested_ids()
    terr = state.sub(Territory)
    rivals = state.sub(Rivals)
    best: tuple[float, int, int] | None = None
    for pid in sorted({n for h in rival.holdings if not h.claim for n in near[h.plaza_id]}):
        if pid in fought:
            continue
        holder = holder_of(state, pid)
        if holder in (UNALIGNED, rival.id) or holder < 0:
            continue
        if holder == PLAYER_ORG_ID:
            hold = terr.hold(pid)
            control = None if hold is None or hold.claim else hold.control_bp
        else:
            other = rivals.rival(holder)
            h = None if other is None else other.holding(pid)
            control = None if h is None or h.claim else h.control_bp
        if control is None or may_attack(state, rival.id, holder) is not None:
            continue
        if holder == PLAYER_ORG_ID:
            theirs = float(len(working_members(state, pid)))
        else:
            assert other is not None
            theirs = rival_committed(terms, other)
        ours = rival_committed(terms, rival)
        odds = 0.5 if ours + theirs <= 0 else ours / (ours + theirs)
        score = (BP - control) / BP + odds + trade[pid] / BP - rival.relation(holder) / 100
        if holder == PLAYER_ORG_ID:  # its personality's weight toward the player
            score *= pers.toward_player_bp / BP
        if best is None or score > best[0]:
            best = (score, pid, holder)
    return None if best is None else (best[1], best[2])


def ally_target(state: CoreState, data: GameData, rival: Rival) -> int | None:
    """PL-M7b: another active rival that would agree to an alliance (`alliance_refusal`),
    preferring shared enemies, then the better relation, then the lower id. Rivals ally only
    with rivals; the player proposes (`propose_alliance`)."""
    from plaza.sim.conflict import alliance_refusal, shared_enemies

    if not state.sub(Conflict).wars_of(rival.id):
        return None  # an alliance is sought against an enemy
    best: tuple[int, int, int] | None = None
    for other in state.sub(Rivals).active():
        if other.id == rival.id or alliance_refusal(state, data, rival.id, other.id):
            continue
        key = (shared_enemies(state, rival.id, other.id), rival.relation(other.id), -other.id)
        if best is None or key > best:
            best = key
    return None if best is None else -best[2]


def _poachable(state: CoreState) -> bool:
    from plaza.sim.members import Members

    return len(state.sub(Members).active_ids(PLAYER_ORG_ID)) > 1


def score(
    data: GameData,
    rival: Rival,
    need: dict[str, float],
    noise: list[float],
    difficulty: str,
    era: float = 1.0,
) -> list[Scored]:
    ai = data.balance.rivals.ai
    pers = data.rivals.personality(rival.personality)
    mult = ai.difficulty.get(difficulty, 1.0)
    out = []
    for action, z in zip(ACTIONS, noise, strict=False):  # PL-M7b: war actions only when on
        w = pers.weights.get(action, 0.0)
        if action in ("poach", "inform"):
            w *= mult * pers.toward_player_bp / BP if action == "poach" else mult
        if action == "contest":  # PL-M7b: difficulty sets aggression (question 6)
            w *= mult * era
        u = need[action] * w + z if need[action] > 0 else float("-inf")
        out.append(Scored(action, u, need[action]))
    return out


def decide(
    state: CoreState,
    rng: RngFactory,
    data: GameData,
    rival_id: int,
    gen: np.random.Generator,
    cash: int,
    costs: int,
    difficulty: str,
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """One rival's December (module docstring). Draws its action noise, then its poaching."""
    ai = data.balance.rivals.ai
    drawn = ACTIONS if data.balance.conflict.enabled else ACTIONS[: -len(WAR_ACTIONS)]
    noise = [float(gen.normal(0.0, ai.noise_sd)) for _ in drawn]
    rival = state.sub(Rivals).rival(rival_id)
    assert rival is not None
    turn = state.turn
    need = needs(state, data, rival, cash, costs)
    from plaza.sim.rivals import violence_year

    year = turn_to_ym(turn, state.meta.start_ym)[0]
    era = ai.violence_contest if violence_year(data, year) else 1.0
    scored = [
        s
        for s in score(data, rival, need, noise, difficulty, era)
        if rival.cooldown(s.action) <= turn
    ]
    scored.sort(key=lambda s: (-s.utility, ACTIONS.index(s.action)))
    logs: list[LogItem] = []
    chosen = [s for s in scored[:1] if s.utility > 0]
    if len(scored) > 1 and scored[1].utility >= ai.second_action_min and chosen:
        chosen.append(scored[1])
    for s in chosen:
        if s.action in COUNCIL_ACTIONS:
            state, agreed = council_agrees(state, rng, data, rival_id, f"rival_{s.action}")
            if not agreed:
                line = f"{{name}}'s council declined to {s.action}."
                state = _news(state, rival_id, s.action, "", 0, line)
                continue
        if s.action == "contest":  # PL-M10 (PL-M8b follow-up 1): the war's report line
            state, item = contest(state, data, rival_id)
            if item is not None:
                logs.append(item)
            continue
        state = _run(state, rng, data, rival_id, s.action)
    return state, tuple(logs)


def council_agrees(
    state: CoreState, rng: RngFactory, data: GameData, rival_id: int, kind: str = MOTION_KIND
) -> tuple[CoreState, bool]:
    """Put a commitment to the rival's council (one motion, its id taken from the counter);
    the state with the counter moved on, and whether the motion passed."""
    terms = data.balance.rivals.council
    rivals = state.sub(Rivals)
    rival = rivals.rival(rival_id)
    assert rival is not None
    motion = Motion(
        id=rivals.next_motion_id,
        body_id=rival.body.id,
        kind=kind,
        subject_id=None,
        threshold_bp=COUNCIL_THRESHOLD_BP,
        opened_turn=state.turn,
    )
    state = state.with_sub(replace(rivals, next_motion_id=motion.id + 1))

    def utility(m: Member) -> float:
        return terms.vote_confidence_weight * (m.confidence - 50.0) / 50.0 + terms.action_utility

    result = tally(
        rival.body,
        motion,
        utility,
        lambda pid: ballot_noise(rng, state.turn, VOTE_STREAM, motion.id, pid, terms.vote_sd),
    )
    return state, result.status == "passed"


def _news(
    state: CoreState, rival_id: int, action: str, kind: str, target: int, line: str
) -> CoreState:
    rivals = state.sub(Rivals)
    rival = rivals.rival(rival_id)
    name = "A rival" if rival is None else rival.name
    text = line.replace("{name}", name)
    text = text[0].upper() + text[1:]
    move = RivalMove(rivals.next_move_id, state.turn, rival_id, action, kind, target, text)
    return state.with_sub(add_news(rivals, move))


def add_news(rivals: Rivals, move: RivalMove, kept: int | None = None) -> Rivals:
    news = (*rivals.news, move)
    if kept is not None and len(news) > kept:
        news = news[-kept:]
    return replace(rivals, news=news, next_move_id=move.id + 1)


def _run(
    state: CoreState, rng: RngFactory, data: GameData, rival_id: int, action: str
) -> CoreState:
    bal = data.balance.rivals
    rivals = state.sub(Rivals)
    rival = rivals.rival(rival_id)
    assert rival is not None
    turn = state.turn
    rival = rival.with_cooldown(action, turn + bal.ai.cooldown_months.get(action, 12))
    state = state.with_sub(rivals.put(rival))
    if action == "expand":
        pid = expand_target(state, data, rival)
        if pid is None:
            return state
        terms = data.balance.territory
        lieutenant = rival.figures[len(rival.holdings) % len(rival.figures)].person_id
        claim = Holding(
            pid, lieutenant, turn, claim=True, control_bp=terms.claim_control_bp,
            loyalty_bp=terms.claim_loyalty_bp,
        )  # fmt: skip
        state = state.with_sub(state.sub(Rivals).put(rival.put_holding(claim)))
        name = _plaza_name(data, pid)
        return _news(state, rival_id, action, "plaza", pid, f"{{name}} moved into {name}.")
    if action == "go_quiet":
        rival = replace(rival, quiet_until=turn + bal.quiet.months - 1)
        state = state.with_sub(state.sub(Rivals).put(rival))
        return _news(state, rival_id, action, "", 0, "{name} went quiet.")
    if action == "launder":
        rival = replace(rival, launder_until=turn + bal.launder.months - 1)
        state = state.with_sub(state.sub(Rivals).put(rival))
        return _news(state, rival_id, action, "", 0, "{name} moved money into lawful business.")
    if action == "inform":
        return _inform(state, data, rival_id)
    if action == "poach":
        return poach(state, rng, data, rival_id)
    if action == "contest":  # PL-M7b
        return _contest(state, data, rival_id)
    if action == "ally":  # PL-M7b
        return _ally(state, data, rival_id)
    return state


def _contest(state: CoreState, data: GameData, rival_id: int) -> CoreState:
    return contest(state, data, rival_id)[0]


def contest(state: CoreState, data: GameData, rival_id: int) -> tuple[CoreState, LogItem | None]:
    """The rival opens its war on `contest_target`. The war's report line (`war_opened`) is
    kept when the war is on the organisation, so the month's report says so (PL-M10; PL-M8b
    follow-up 1); a war between rivals is World news only."""
    from plaza.sim.conflict import open_war

    rival = state.sub(Rivals).rival(rival_id)
    assert rival is not None
    target = contest_target(state, data, rival)
    if target is None:
        return state, None
    state, _war, item = open_war(state, data, rival_id, target[1], target[0])
    return state, item if target[1] == PLAYER_ORG_ID else None


def _ally(state: CoreState, data: GameData, rival_id: int) -> CoreState:
    from plaza.sim.conflict import form_alliance

    rival = state.sub(Rivals).rival(rival_id)
    assert rival is not None
    other = ally_target(state, data, rival)
    if other is None:
        return state
    state, _alliance, _item = form_alliance(state, data, rival_id, other)
    return state


def _inform(state: CoreState, data: GameData, rival_id: int) -> CoreState:
    """The agency's intel on the hottest other organisation rises (sub-task 11), up to
    `agency.informants.intel_max_bp` like every intel source (PL-M10); intel already above the
    cap is not lowered."""
    from plaza.sim.agency_state import Enforcement

    rival = state.sub(Rivals).rival(rival_id)
    assert rival is not None
    target = inform_target(state, data, rival)
    if target is None:
        return state
    kind = "organisation" if target == PLAYER_ORG_ID else "rival"
    enf = state.sub(Enforcement)
    now = enf.intel_on(kind, target)
    cap = data.balance.agency.informants.intel_max_bp
    bp = max(now, min(now + data.balance.rivals.inform.intel_bp, cap))
    state = state.with_sub(enf.put_intel(kind, target, bp))
    if target == PLAYER_ORG_ID:  # the player learns the outcome, not who
        return _news(
            state, 0, "inform", "organisation", target, "A rival informed on the organisation."
        )
    other = state.sub(Rivals).rival(target)
    name = "a rival" if other is None else other.name
    return _news(state, rival_id, "inform", "organisation", target, f"{{name}} informed on {name}.")


# --- poaching (sub-task 8) -------------------------------------------------------------------


def poach_targets(state: CoreState, data: GameData, count: int) -> list[int]:
    """The player's members a rival approaches: lowest visible pay against the market rate
    first (never a hidden value), the leader never; ties to the lower id."""
    from plaza.sim.members import Members
    from plaza.sim.recruitment import market_rate_cents
    from plaza.sim.structure import root_leader

    members = state.sub(Members)
    leader = root_leader(state)
    scored = []
    for e in members.employments:
        if e.entity_id != PLAYER_ORG_ID or e.status != "active" or e.person_id == leader:
            continue
        person = members.person(e.person_id)
        if person is None:
            continue
        market = max(market_rate_cents(data.balance, person), 1)
        scored.append((e.salary_cents * BP // market, e.person_id))
    return [pid for _, pid in sorted(scored)[:count]]


def poach_chance_bp(state: CoreState, data: GameData, person_id: int) -> int:
    """The answer's chance: base, low morale, low loyalty, pay below the market and the
    hidden poachability; capped (the engine's, never shown)."""
    from plaza.sim.members import Members
    from plaza.sim.recruitment import Recruitment, market_rate_cents

    terms = data.balance.rivals.poach
    members = state.sub(Members)
    person = members.person(person_id)
    if person is None:
        return 0
    e = next(e for e in members.employments if e.person_id == person_id and e.status == "active")
    morale = next(
        (s.morale for s in state.sub(Recruitment).person_states if s.person_id == person_id), None
    )
    market = max(market_rate_cents(data.balance, person), 1)
    shortfall = max(market - e.salary_cents, 0) * BP // market
    chance = terms.base_bp
    chance += round((50.0 - (50.0 if morale is None else morale)) * 30)  # tunable-exempt: per point
    chance += round((10.0 - person.personality["loyalty"]) * 100)  # tunable-exempt
    chance += round((person.hidden["poachability"] - 10.0) * 100)  # tunable-exempt
    chance += shortfall // 2
    return min(max(chance, 0), terms.cap_bp)


def poach(state: CoreState, rng: RngFactory, data: GameData, rival_id: int) -> CoreState:
    """Up to `per_year` approaches; each answered on `poach`, key (person_id,). An accepted
    approach ends the employment ("defected"): the member joins the rival's pools and the
    rival's intel on the player rises by `contacts_intel_bp` x their exposure / 100."""
    from plaza.sim.recruitment import commit, lose_member
    from plaza.sim.recruitment import holder_of as people_holder
    from plaza.sim.structure import tidy

    terms = data.balance.rivals.poach
    approached = poach_targets(state, data, terms.per_year)
    took = 0
    for pid in approached:
        gen = rng.stream(state.turn, "poach", pid)  # POACH_STREAM, core row 19
        u = float(gen.random())
        if u * BP >= poach_chance_bp(state, data, pid):
            continue
        from plaza.sim.members import Members

        person = state.sub(Members).person(pid)
        assert person is not None
        exposure = _exposure(state, data, pid)
        h, _item = lose_member(people_holder(state), PLAYER_ORG_ID, pid, "defected")
        state = tidy(commit(state, h))
        rivals = state.sub(Rivals)
        rival = rivals.rival(rival_id)
        assert rival is not None
        rival = _join_pool(rival, person.role, data)
        rival = rival.with_intel(
            PLAYER_ORG_ID, rival.intel_on(PLAYER_ORG_ID) + terms.contacts_intel_bp * exposure // 100
        )
        state = state.with_sub(rivals.put(rival))
        who = f"{person.first_name} {person.last_name}"
        state = _news(state, rival_id, "poach", "member", pid, f"{who} defected to {{name}}.")
        took += 1
    if not took and approached:
        state = _news(state, rival_id, "poach", "organisation", PLAYER_ORG_ID,
                      "{name} approached the organisation's members; none left.")  # fmt: skip
    return state


def _exposure(state: CoreState, data: GameData, person_id: int) -> int:
    """The member's exposure to the organisation, 0-100 (PL-0013)."""
    from plaza.sim.structure import exposure_bp

    return exposure_bp(state, data).get(person_id, 0) // 100


def _join_pool(rival: Rival, role: str, data: GameData) -> Rival:
    from plaza.sim.rivals_state import Pool

    pools = list(rival.pools)
    for n, p in enumerate(pools):
        if p.role == role:
            pools[n] = replace(p, members=p.members + 1)
            return replace(rival, pools=tuple(pools))
    pools.append(Pool(role, 1, data.balance.rivals.generation.default_security))
    return replace(rival, pools=tuple(sorted(pools, key=lambda p: p.role)))


__all__ = ["BANDS", "decide", "strength_band"]
