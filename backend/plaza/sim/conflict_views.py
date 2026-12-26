"""What the player sees of wars and alliances (PL-M7b sub-tasks 23 and 24): pure views.

Hidden values stay in the engine (SC-0008, brief question 12). The player's side is shown in
full: its strength's terms use each member's revealed midpoint, so Explain is exact. A rival's
side is shown as an estimate: its strength as a range from its members' band (the lines of
`rivals.strength_bands`) at a nominal strength a member (`shown_member_strength`), widened by
`shown_width_bp` and narrowed toward `shown_narrow_bp` by the player's intel on it; a plaza a
rival holds shows its control as a band word. The month's shift is explained with the
player's strength, the rival's range, the intensity and `k`; "local events and what the
estimate leaves out" is the rest, so the lines add up to the shift applied without giving
the rival's true strength or the noise apart.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.kernel.hidden import view
from simcore.kernel.ledger import LedgerBalances
from simcore.state import CoreState

from plaza.sim.conflict import (
    defender_control,
    dirty_cash,
    monthly_cost,
    months_of_cash,
    org_name,
    plaza_name,
    shift_bp,
    strength,
    war_factor,
)
from plaza.sim.conflict_data import BP
from plaza.sim.conflict_state import ATTACKER, DEFENDER, Conflict, Front, War
from plaza.sim.corridor_politics import projection_bp
from plaza.sim.data_models import GameData
from plaza.sim.errors import PlazaNotFoundError, WarNotFoundError
from plaza.sim.rivals_holdings import BANDS
from plaza.sim.rivals_state import Rival, Rivals
from plaza.sim.sitdowns.state import Sitdowns
from plaza.sim.state import PLAYER_ORG_ID

type ExplainUnit = Literal["strength", "bp", "factor", "cents", "count", "months"]

HUNDREDTHS: Final = 100  # tunable-exempt: strength and factors are shown in hundredths
CONTROL_BANDS: Final = ((7500, "firm"), (5000, "steady"), (2500, "shaky"), (0, "slipping"))


@dataclass(frozen=True, slots=True)
class ExplainLine:
    label: str
    value: int  # in the unit's terms: strength and factors in hundredths
    unit: ExplainUnit


@dataclass(frozen=True, slots=True)
class FrontView:
    plaza_id: int
    plaza: str
    holder: str
    control_bp: int | None  # the player's plaza only
    control: str  # a band word for a rival's plaza; the player's too
    shift_bp: int  # last month's change toward the attacker
    changed_hands: bool


@dataclass(frozen=True, slots=True)
class SideView:
    org_id: int
    name: str
    role: Literal["attacker", "defender"]
    intensity: str
    members_lost: int
    spending_cents: int | None  # the player's side only
    cost_cents: int | None  # the player's side only
    heat_bp: int | None  # the player's side only
    press_bp: int | None  # the player's side only


@view(source=War)
@dataclass(frozen=True, slots=True)
class WarView:
    id: int
    status: str
    end_reason: str
    opened_turn: int
    ended_turn: int | None
    months: int
    player_role: Literal["attacker", "defender", "none"]
    attacker: SideView
    defender: SideView
    fronts: tuple[FrontView, ...]
    taken: tuple[tuple[str, str], ...]  # (plaza, the organisation that took it)
    monthly_cost_cents: int | None  # the player's, at its intensity and spending
    months_of_cash: int | None
    truce_offered: bool
    truce_proposed: bool = False  # PL-M15: by word, this month


@dataclass(frozen=True, slots=True)
class AllianceView:
    id: int
    a: str
    b: str
    a_id: int
    b_id: int
    since_turn: int
    break_pending: bool  # a break_alliance motion is before the council


@dataclass(frozen=True, slots=True)
class WarExplain:
    """`lines` add up to `base` (strength) or to `total` (shift); `notes` beside them. For
    strength, `total` is `base` times the multiplier in `notes`. A rival's side gives
    `low` and `high` instead of exact terms."""

    war_id: int
    plaza_id: int
    kind: Literal["strength", "shift"]
    org: str
    exact: bool
    base: int
    total: int
    low: int | None
    high: int | None
    unit: ExplainUnit
    lines: tuple[ExplainLine, ...]
    notes: tuple[ExplainLine, ...]


def _h(x: float) -> int:
    return round(x * HUNDREDTHS)


def _band(value: int) -> str:
    return next(word for line, word in CONTROL_BANDS if value >= line)


def _war(state: CoreState, war_id: int) -> War:
    war = state.sub(Conflict).war(war_id)
    if war is None:
        raise WarNotFoundError(f"no war {war_id}")
    return war


def _front_view(state: CoreState, data: GameData, war: War, plaza_id: int) -> FrontView:
    front = war.front(plaza_id) or Front(plaza_id)
    holder = war.defender
    if war.active and not front.changed_hands:
        control = defender_control(state, war, plaza_id)
    else:
        control = None
    shown = control if holder == PLAYER_ORG_ID else None
    return FrontView(
        plaza_id=plaza_id,
        plaza=plaza_name(data, plaza_id),
        holder=org_name(state, holder),
        control_bp=shown,
        control="" if control is None else _band(control),
        shift_bp=front.shift_bp,
        changed_hands=front.changed_hands,
    )


def _side(state: CoreState, war: War, side: str) -> SideView:
    org = war.attacker if side == ATTACKER else war.defender
    t = war.totals(side)
    mine = org == PLAYER_ORG_ID
    return SideView(
        org_id=org,
        name=org_name(state, org),
        role="attacker" if side == ATTACKER else "defender",
        intensity=war.intensity(side),
        members_lost=t.members_lost,
        spending_cents=war.spending(side) if mine else None,
        cost_cents=t.cost_cents if mine else None,
        heat_bp=t.heat_bp if mine else None,
        press_bp=t.press_bp if mine else None,
    )


def player_cost(state: CoreState, data: GameData, war: War) -> int:
    """The player's monthly cost now: its committed members at its intensity, plus spending."""
    from plaza.sim.conflict import working_members

    side = war.side_of(PLAYER_ORG_ID)
    assert side is not None
    committed = sum(len(working_members(state, p)) for p in war.plazas)
    return monthly_cost(data.balance.conflict, war, side, committed)


def war_view(
    state: CoreState, data: GameData, war: War, balances: LedgerBalances | None = None
) -> WarView:
    side = war.side_of(PLAYER_ORG_ID)
    cost = cash_months = None
    if side is not None and war.active:
        cost = player_cost(state, data, war)
        if balances is not None:
            cash_months = months_of_cash(dirty_cash(dict(balances), PLAYER_ORG_ID), cost)
    plazas = sorted({*war.plazas, *(f.plaza_id for f in war.fronts)})
    return WarView(
        id=war.id,
        status=war.status,
        end_reason=war.end_reason,
        opened_turn=war.opened_turn,
        ended_turn=None if war.active else war.ended_turn,
        months=war.months,
        player_role="none" if side is None else ("attacker" if side == ATTACKER else "defender"),
        attacker=_side(state, war, ATTACKER),
        defender=_side(state, war, DEFENDER),
        fronts=tuple(_front_view(state, data, war, p) for p in plazas),
        taken=tuple((plaza_name(data, p), org_name(state, o)) for p, o in war.taken),
        monthly_cost_cents=cost,
        months_of_cash=cash_months,
        truce_offered=any(o.war_id == war.id for o in state.sub(Conflict).offers),
        truce_proposed=state.sub(Sitdowns).proposed_in(war.id, state.turn),
    )


def wars_view(
    state: CoreState, data: GameData, balances: LedgerBalances | None = None
) -> tuple[WarView, ...]:
    """Every war, newest first: the player's and those between rivals (World news shows
    them; their figures are outcomes only)."""
    wars = sorted(state.sub(Conflict).wars, key=lambda w: -w.id)
    return tuple(war_view(state, data, w, balances) for w in wars)


def war_detail(
    state: CoreState, data: GameData, war_id: int, balances: LedgerBalances | None = None
) -> WarView:
    return war_view(state, data, _war(state, war_id), balances)


def alliances_view(state: CoreState) -> tuple[AllianceView, ...]:
    from plaza.sim.council_state import Council

    pending = {
        m.subject_id for m in state.sub(Council).open_motions() if m.kind == "break_alliance"
    }
    return tuple(
        AllianceView(
            id=a.id,
            a=org_name(state, a.a),
            b=org_name(state, a.b),
            a_id=a.a,
            b_id=a.b,
            since_turn=a.since_turn,
            break_pending=a.id in pending,
        )
        for a in state.sub(Conflict).alliances
    )


# --- a rival's shown strength ---------------------------------------------------------------------


def shown_range(
    state: CoreState, data: GameData, war: War, side: str, plaza_id: int | None = None
) -> tuple[int, int]:
    """A rival side's strength on one plaza as (low, high) hundredths, from shown values only:
    its members' band, the plazas it holds, its intensity's committed share and allies'
    count; never its pools, morale or intel. With a plaza, PL-M14's projection factor too
    (it follows from holdings the player sees)."""
    org = war.attacker if side == ATTACKER else war.defender
    rival = state.sub(Rivals).rival(org)
    terms = data.balance.conflict.strength
    if rival is None:
        return (0, 0)
    lo_m, hi_m = _band_members(data, rival)
    held = max(1, len(rival.held_ids()))
    per = terms.rival_share_bp / BP / held * terms.shown_member_strength
    intel = 0  # the player gathers no intel on rivals in PL-M7 (question 9): the widest range
    width = terms.shown_width_bp - (terms.shown_width_bp - terms.shown_narrow_bp) * intel // BP
    if plaza_id is not None:
        per = per * projection_bp(state, data, org, plaza_id) / BP
    low = lo_m * per * (BP - width) / BP
    high = hi_m * per * (BP + width) / BP
    return (_h(low), _h(high))


def _band_members(data: GameData, rival: Rival) -> tuple[int, int]:
    lines = list(data.balance.rivals.strength_bands)
    band = sum(rival.members >= line for line in lines)
    low = 0 if band == 0 else lines[band - 1]
    high = lines[band] if band < len(lines) else lines[-1] * 2
    return (low, high)


# --- Explain -------------------------------------------------------------------------------------


def _plaza_in(war: War, plaza_id: int) -> None:
    if plaza_id not in war.plazas and war.front(plaza_id) is None:
        raise PlazaNotFoundError(f"plaza {plaza_id} is not fought over in war {war.id}")


def explain_strength(
    state: CoreState, data: GameData, war_id: int, plaza_id: int, org_id: int = PLAYER_ORG_ID
) -> WarExplain:
    """One side's strength on one plaza now: the player's term by term (members by revealed
    midpoint, spending, allies) times the intelligence multiplier; a rival's as a range."""
    war = _war(state, war_id)
    _plaza_in(war, plaza_id)
    side = war.side_of(org_id)
    if side is None:
        raise WarNotFoundError(f"organisation {org_id} is not in war {war_id}")
    name = org_name(state, org_id)
    if org_id != PLAYER_ORG_ID:
        rival = state.sub(Rivals).rival(org_id)
        assert rival is not None
        low, high = shown_range(state, data, war, side, plaza_id)
        lo_m, hi_m = _band_members(data, rival)
        held = len(rival.held_ids())
        lines = (
            ExplainLine(
                f"Members: {BANDS[_band_index(data, rival)]} ({lo_m}-{hi_m})", hi_m, "count"
            ),
            ExplainLine(f"Plazas it holds: {held}", held, "count"),
            ExplainLine(f"Intensity: {war.intensity(side)}", 0, "factor"),
            ExplainLine("Allies in the war", len(state.sub(Conflict).allies_of(org_id)), "count"),
        )
        notes: tuple[ExplainLine, ...] = (
            ExplainLine("Estimate, low", low, "strength"),
            ExplainLine("Estimate, high", high, "strength"),
        )
        return WarExplain(war.id, plaza_id, "strength", name, False, 0, 0, low, high,
                          "strength", lines, notes)  # fmt: skip
    s = strength(state, data, war, side, plaza_id)
    out = [
        ExplainLine(
            f"{_person(state, m.person_id)} ({m.role}): weight {m.role_weight:.2f} x security "
            f"{m.security:.1f} / 10 x morale {m.morale_band} {m.morale_factor:.2f}",
            _h(m.value),
            "strength",
        )
        for m in s.members
    ]
    if s.projection_bp != BP:  # PL-M14
        lost = _h(s.members_term) - sum(line.value for line in out)
        away = f"Fighting outside the home region: members count {s.projection_bp // 100}%"
        out.append(ExplainLine(away, lost, "strength"))
    if not s.members:
        out.append(ExplainLine("No one works the plaza", 0, "strength"))
    out.append(ExplainLine("Spending", _h(s.spending_term), "strength"))
    out.append(ExplainLine("Allies' committed share", _h(s.allies_term), "strength"))
    base = sum(line.value for line in out)
    mult = _h(s.multiplier)
    notes = (
        ExplainLine("Counter-intelligence (head of security)", _h(s.counter_intel), "factor"),
        ExplainLine("Intelligence on the other side", _h(s.intel), "factor"),
        ExplainLine("Multiplier", mult, "factor"),
    )
    total = base * mult // HUNDREDTHS
    return WarExplain(war.id, plaza_id, "strength", name, True, base, total, None, None,
                      "strength", tuple(out), notes)  # fmt: skip


def _band_index(data: GameData, rival: Rival) -> int:
    return sum(rival.members >= line for line in data.balance.rivals.strength_bands)


def _person(state: CoreState, person_id: int) -> str:
    from plaza.sim.council import name_of

    return name_of(state, person_id)


def explain_shift(state: CoreState, data: GameData, war_id: int, plaza_id: int) -> WarExplain:
    """Last month's shift on one plaza (positive: toward the attacker): `k` x the war's
    intensity factor x the strength share, plus local events. With a rival on a side its
    strength is the midpoint of the estimate, and the rest of the shift is one line."""
    war = _war(state, war_id)
    _plaza_in(war, plaza_id)
    front = war.front(plaza_id)
    if front is None:
        raise PlazaNotFoundError(f"no month has been fought over plaza {plaza_id} yet")
    terms = data.balance.conflict
    factor = war_factor(terms, war)
    shown: dict[str, float] = {}
    exact = True
    for side in (ATTACKER, DEFENDER):
        org = war.attacker if side == ATTACKER else war.defender
        if org == PLAYER_ORG_ID:
            shown[side] = front.attacker_strength if side == ATTACKER else front.defender_strength
        else:
            low, high = shown_range(state, data, war, side, plaza_id)
            shown[side] = (low + high) / 2 / HUNDREDTHS
            exact = False
    expected = shift_bp(terms, factor, shown[ATTACKER], shown[DEFENDER], 0)
    rest = front.shift_bp - expected
    label = "Local events" if exact else "Local events and what the estimate leaves out"
    lines = (
        ExplainLine(f"k {terms.k_bp} x intensity {factor} x the strength share", expected, "bp"),
        ExplainLine(label, rest, "bp"),
    )
    notes = (
        ExplainLine(f"{org_name(state, war.attacker)} (attacker)", _h(shown[ATTACKER]), "strength"),
        ExplainLine(f"{org_name(state, war.defender)} (defender)", _h(shown[DEFENDER]), "strength"),
        ExplainLine("Intensity factor", factor * HUNDREDTHS, "factor"),
        ExplainLine("Most a month moves", terms.max_shift_bp, "bp"),
    )
    return WarExplain(war.id, plaza_id, "shift", org_name(state, PLAYER_ORG_ID), exact,
                      front.shift_bp, front.shift_bp, None, None, "bp", lines, notes)  # fmt: skip
