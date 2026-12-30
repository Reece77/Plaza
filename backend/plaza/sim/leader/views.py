"""What the Leader and Family screens show (PL-M18 sub-tasks 14-15; ADR PL-0021; SC-0008).

Built from shown values only: the leader's own stress, energy, persona, lifestyle, protection
and account; the warning; the family's partner and relationship; adult heirs with the ranges the
organisation has revealed and a readiness band. Never a minor (content rule 3), a potential, a
hidden trait, a chance of death, a pressure draw or a true value. Nothing here draws.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from simcore.kernel.calendar import format_turn
from simcore.kernel.ledger import LedgerBalances
from simcore.people.reveal import revealed_range
from simcore.state import CoreState

from plaza.sim.council import LEADERSHIP, name_of, revealed_mid
from plaza.sim.data_models import GameData
from plaza.sim.family.heirs import readiness
from plaza.sim.family.month import age_of
from plaza.sim.family.state import NEVER, Family, Relative
from plaza.sim.fronts import LEADER_ACCOUNT, balance_of
from plaza.sim.leader.config import TRAITS
from plaza.sim.leader.month import energy_budget, ensure_leader
from plaza.sim.leader.persona import top_trait
from plaza.sim.leader.state import STANDARD, Leader, LeaderLife
from plaza.sim.leader.stress import in_war, personal_band
from plaza.sim.members import Members
from plaza.sim.state import CAMPAIGN_COMPLETE, SaveInfo, last_turn
from plaza.sim.structure import player_person

STRESS_LABELS: Final[dict[str, str]] = {
    "energy": "Energy used above comfort",
    "personal_heat": "Personal heat",
    "organisation_heat": "The organisation's heat",
    "case": "A case against the leader",
    "war": "The organisation at war",
    "low_confidence": "The council's confidence low",
    "critical_event": "Critical events answered",
    "family_pressure": "Pressure on the family",
    "family_time": "Family time",
    "lifestyle": "Lifestyle",
    "rest": "A month's rest",
}
READINESS_LABELS: Final[dict[str, str]] = {
    "not_ready": "Not ready",
    "developing": "Developing",
    "ready": "Ready",
    "strong": "Strong",
}
ENDINGS: Final[dict[str, str]] = {
    "": "",
    "death": "Died",
    "capture": "Captured",
    "deposed": "Deposed",
    "campaign_end": "Campaign end",
}


@dataclass(frozen=True, slots=True)
class CauseView:
    month: str
    source: str
    points: float


@dataclass(frozen=True, slots=True)
class TraitView:
    key: str
    label: str
    value: int
    explain: str
    causes: tuple[CauseView, ...]  # newest first


@dataclass(frozen=True, slots=True)
class StressPartView:
    key: str
    label: str
    points: float


@dataclass(frozen=True, slots=True)
class GenerationView:
    person_id: int
    name: str
    from_label: str
    to_label: str
    how: str
    heir: bool


@dataclass(frozen=True, slots=True)
class LeaderView:
    person_id: int
    name: str
    age: int
    stress: int
    stress_before: int
    burnt_out: bool
    burnout_open: bool  # a burnout the player has not answered
    stress_parts: tuple[StressPartView, ...]
    energy_budget: int
    energy_left: int
    family_time: int
    traits: tuple[TraitView, ...]
    known_as: str | None
    lean: str
    lifestyle: str
    protection: str
    account_cents: int
    warned: bool
    warning_months: int
    ground_until: str | None
    generations: tuple[GenerationView, ...]
    length: str
    last_month: str
    at_end: bool  # the campaign is complete and the choice is open
    can_choose_dynasty: bool


def _label(state: CoreState, turn: int) -> str:
    return format_turn(turn, state.meta.start_ym)


def leader_view(state: CoreState, data: GameData, balances: LedgerBalances) -> LeaderView:
    state = ensure_leader(state, data) if state.meta.status == "active" else state
    pid = player_person(state)
    leader = state.sub(Leader)
    life = leader.life(pid) or LeaderLife(person_id=pid, since_turn=state.turn)
    person = state.sub(Members).person(pid)
    traits = []
    for t in TRAITS:
        tdef = data.leader.trait(t)
        causes = tuple(
            CauseView(_label(state, c.turn), _source_label(data, c.source), round(c.points, 1))
            for c in reversed(life.causes)
            if c.trait == t
        )
        traits.append(TraitView(t, tdef.label, round(life.trait(t)), tdef.explain, causes))
    top = top_trait(data, life)
    gens = tuple(
        GenerationView(
            g.person_id,
            name_of(state, g.person_id),
            _label(state, g.from_turn),
            "" if g.to_turn == NEVER else _label(state, g.to_turn),
            ENDINGS.get(g.how, g.how),
            g.heir,
        )
        for g in leader.generations
    )
    complete = state.meta.status == CAMPAIGN_COMPLETE
    open_choice = leader.length == STANDARD and not leader.declined
    burnt = person is not None and person.burnt_out
    return LeaderView(
        person_id=pid,
        name=name_of(state, pid),
        age=0 if person is None else age_of(state.turn, person.birth_turn),
        stress=0 if person is None else round(person.strain),
        stress_before=round(life.stress_before),
        burnt_out=burnt,
        burnout_open=burnt and not life.burnout_answered,
        stress_parts=tuple(
            StressPartView(p.key, STRESS_LABELS.get(p.key, p.key), round(p.points, 1))
            for p in life.stress_parts
        ),
        energy_budget=energy_budget(data, person),
        energy_left=life.energy_left,
        family_time=life.family_time,
        traits=tuple(traits),
        known_as=None if top is None else data.leader.trait(top).words,
        lean=life.lean,
        lifestyle=life.lifestyle,
        protection=life.protection,
        account_cents=balance_of(balances, LEADER_ACCOUNT),
        warned=life.warning_months > 0,
        warning_months=life.warning_months,
        ground_until=None if life.ground_until <= state.turn else _label(state, life.ground_until),
        generations=gens,
        length=leader.length,
        last_month=_label(state, last_turn(state)),
        at_end=complete and open_choice,
        can_choose_dynasty=open_choice and state.meta.status in ("active", CAMPAIGN_COMPLETE),
    )


def _source_label(data: GameData, key: str) -> str:
    sdef = data.leader.source(key)
    return key if sdef is None else sdef.label


def exposed(state: CoreState, data: GameData) -> bool:
    """The warning's condition, as the screens may show it (shown values only)."""
    pid = player_person(state)
    return personal_band(state, data, pid) >= data.balance.leader.risk.band and in_war(state)


# --- the family ------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PartnerView:
    name: str
    age: int
    since: str
    relationship: int
    low_months: int


@dataclass(frozen=True, slots=True)
class HeirView:
    index: int
    name: str
    age: int
    of_age_since: str
    person_id: int | None  # a member id once they joined
    joined: str | None
    leadership_lo: int
    leadership_hi: int
    readiness: str
    readiness_label: str
    own_way_by: str | None  # the month they go their own way if not brought in


@dataclass(frozen=True, slots=True)
class FamilyView:
    setting: str
    setting_label: str
    active: bool
    head_name: str
    partner: PartnerView | None
    former_partners: int
    heirs: tuple[HeirView, ...]
    family_time: int
    family_time_max: int
    relationship_trend: float  # last month's bond step before pressure (shown setting)


def _heir_view(state: CoreState, data: GameData, r: Relative, leader_id: int) -> HeirView:
    lo, hi = 1, 20
    if r.person_id:
        person = state.sub(Members).person(r.person_id)
        if person is not None:
            lo, hi = revealed_mid(state, person, LEADERSHIP)
    elif r.heir is not None and r.reveal is not None:
        lo, hi = revealed_range(r.heir, r.reveal, LEADERSHIP)
    band = readiness(state, data, r, leader_id)
    own_way = None
    if not r.person_id:
        own_way = _label(state, r.came_of_age_turn + data.balance.family.heir.own_way_months)
    return HeirView(
        index=r.index,
        name=f"{r.first_name} {r.last_name}".strip(),
        age=age_of(state.turn, r.birth_turn),
        of_age_since=_label(state, r.came_of_age_turn),
        person_id=r.person_id or None,
        joined=None if r.joined_turn == NEVER else _label(state, r.joined_turn),
        leadership_lo=lo,
        leadership_hi=hi,
        readiness=band,
        readiness_label=READINESS_LABELS[band],
        own_way_by=own_way,
    )


def family_view(state: CoreState, data: GameData) -> FamilyView:
    """The family as the player sees it: adults only (content rule 3)."""
    from plaza.sim.family.month import bond_step

    fam = state.sub(Family)
    pid = player_person(state)
    life = state.sub(Leader).life(pid)
    ftime = 0 if life is None else life.family_time
    partner = fam.partner() if fam.active else None
    pv = None
    if partner is not None:
        pv = PartnerView(
            name=f"{partner.first_name} {partner.last_name}".strip(),
            age=age_of(state.turn, partner.birth_turn),
            since=_label(state, partner.since_turn),
            relationship=round(fam.relationship),
            low_months=fam.low_months,
        )
    person = state.sub(Members).person(pid)
    trend = bond_step(data, ftime, person is not None and person.burnt_out) if pv else 0.0
    heirs = tuple(
        _heir_view(state, data, r, pid)
        for r in fam.adult_heirs()
        if r.shown and (r.person_id == 0 or r.person_id in _active(state))
    )
    return FamilyView(
        setting=fam.setting,
        setting_label=data.family.setting(fam.setting).label,
        active=fam.active,
        head_name=name_of(state, fam.head_id) if fam.head_id else "",
        partner=pv,
        former_partners=sum(1 for r in fam.relatives if r.relation == "former_partner"),
        heirs=heirs,
        family_time=ftime,
        family_time_max=data.balance.leader.energy.family_time_max,
        relationship_trend=round(trend, 1),
    )


def _active(state: CoreState) -> set[int]:
    from plaza.sim.council import active_member_ids

    return active_member_ids(state)


def campaign_turns(state: CoreState) -> int:
    return state.sub(SaveInfo).campaign_turns


# --- the council's succession (PL-M18 sub-task 15) ------------------------------------------------


@dataclass(frozen=True, slots=True)
class CandidateView:
    """One member the council would weigh if the leader were lost now, with the shown rating
    (revealed leadership midpoint + confidence x weight, plus an heir's bonus)."""

    person_id: int
    name: str
    rank: str
    holder: bool
    heir: bool
    rating: float


@dataclass(frozen=True, slots=True)
class SuccessionView:
    basis: str  # "holders" (the seated holders choose) or "rank" (members at holder rank)
    candidates: tuple[CandidateView, ...]


def succession_view(state: CoreState, data: GameData) -> SuccessionView:
    """The pool `council.leader_lost` would weigh this month, best first (shown values only:
    the choice itself adds a draw-free tie-break inside sim-core's `succeed`)."""
    from plaza.sim.council import active_member_ids, rank_at_least, succession_rating
    from plaza.sim.council_state import Council
    from plaza.sim.family.heirs import heir_bonus

    council = state.sub(Council)
    pid = player_person(state)
    active = active_member_ids(state)
    seated = [h.person_id for h in council.seated() if h.person_id in active and h.person_id != pid]
    members = state.sub(Members)
    rank = data.balance.council.holder_min_rank
    pool = seated or [
        m
        for m in sorted(active)
        if m != pid and (p := members.person(m)) is not None and rank_at_least(data, p.level, rank)
    ]
    bonus = heir_bonus(state, data, pid)
    out = []
    for m in sorted({*pool, *bonus}):
        person = members.person(m)
        if person is None:
            continue
        rating = succession_rating(state, data, m) + bonus.get(m, 0.0)
        out.append(
            CandidateView(
                person_id=m,
                name=name_of(state, m),
                rank=person.level,
                holder=council.holder(m) is not None,
                heir=m in bonus,
                rating=round(rating, 1),
            )
        )
    out.sort(key=lambda c: (-c.rating, c.person_id))
    return SuccessionView("holders" if seated else "rank", tuple(out))
