"""What the player sees of territory (PL-M3a; spec 9, 17; SC-0008).

Territory is the player's own: holder, control, loyalty, tax level, spending and yield are
shown exactly. Explain is built from the numbers the territory phase uses, and every term
comes from displayed values (members by role and headcount, money, control and loyalty), so
it reveals nothing hidden. Values are basis points (0-10,000) or cents; the front end shows
basis points as 0-100.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.state import CoreState

from plaza.sim.books_state import Books, UnpaidKind
from plaza.sim.council import no_holder_penalty_bp
from plaza.sim.custody import LEADER_IN_CUSTODY, custody_note_bp
from plaza.sim.data_models import GameData
from plaza.sim.errors import PlazaNotFoundError
from plaza.sim.heat import band_name, heat_pressure_bp, plaza_heat_terms
from plaza.sim.holders import claimant_of, holder_of
from plaza.sim.rivals_holdings import rival_pressure
from plaza.sim.structure import org_view
from plaza.sim.territory import (
    control_target,
    drift,
    loyalty_target,
    months_to_held,
    neighbour_ids,
    plaza_by_id,
    plaza_of_members,
    weights_by_plaza,
    yield_breakdown,
)
from plaza.sim.territory_actions import can_attack
from plaza.sim.territory_data import BP
from plaza.sim.territory_state import UNALIGNED, PlazaHold, Territory
from plaza.sim.world_data import Plaza

PLAYER: Final = "player"
UNALIGNED_LABEL: Final = "unaligned"

type Unit = Literal["bp", "cents", "count", "months"]


@dataclass(frozen=True, slots=True)
class PlazaStateView:
    plaza_id: int
    holder: Literal["player", "unaligned"]
    claim: bool
    contested: bool
    control_bp: int | None
    control_target_bp: int | None
    loyalty_bp: int | None
    tax_level: str | None
    yield_cents: int  # last month's tax
    upkeep_cents: int
    patronage_cents: int
    unit_ids: tuple[int, ...]
    members: int  # members working the plaza
    can_claim: bool  # unaligned, next to a held plaza, and no splinter's (PL-M6)
    months_to_held: tuple[int | None, int | None] | None  # a claim's estimate (lo, hi)
    can_attack: bool = False  # PL-M7b: a rival's, next to a held plaza; a unit sent opens a war


@dataclass(frozen=True, slots=True)
class TerritoryView:
    home_plaza_id: int
    plazas: tuple[PlazaStateView, ...]  # every plaza on the map, by id


@dataclass(frozen=True, slots=True)
class ExplainLine:
    label: str
    value: int
    unit: Unit


@dataclass(frozen=True, slots=True)
class PlazaExplain:
    """`lines` add up to `total` (control: points of the target), or multiply to it (yield:
    the tax base times each factor in basis points); `notes` are shown beside them."""

    plaza_id: int
    kind: Literal["control", "yield"]
    total: int
    unit: Unit
    lines: tuple[ExplainLine, ...]
    notes: tuple[ExplainLine, ...]


def _plaza(data: GameData, plaza_id: int) -> Plaza:
    plaza = plaza_by_id(data, plaza_id)
    if plaza is None:
        raise PlazaNotFoundError(f"no plaza {plaza_id}")
    return plaza


def territory_view(state: CoreState, data: GameData) -> TerritoryView:
    terr = state.sub(Territory)
    view = org_view(state)
    weights, counts = weights_by_plaza(state, data, view)
    pressure = heat_pressure_bp(state, data, view)  # PL-M5a
    rivals = {pid: p.bp for pid, p in rival_pressure(state, data).items()}  # PL-M7a
    held = set(terr.held_ids())
    out = []
    for plaza in data.plazas.plazas:
        hold = terr.hold(plaza.id)
        if hold is None:
            out.append(
                PlazaStateView(
                    plaza_id=plaza.id,
                    holder=UNALIGNED_LABEL,
                    claim=False,
                    contested=False,
                    control_bp=None,
                    control_target_bp=None,
                    loyalty_bp=None,
                    tax_level=None,
                    yield_cents=0,
                    upkeep_cents=0,
                    patronage_cents=0,
                    unit_ids=(),
                    members=0,
                    can_claim=bool(held.intersection(neighbour_ids(data, plaza.id)))
                    and holder_of(state, plaza.id) == UNALIGNED  # PL-M6, PL-M7a: no one's
                    and claimant_of(state, plaza.id) == UNALIGNED,
                    months_to_held=None,
                    can_attack=bool(held.intersection(neighbour_ids(data, plaza.id)))
                    and can_attack(state, data, plaza.id),
                )
            )
            continue
        target = control_target(
            data,
            plaza,
            hold,
            weights.get(plaza.id, 0.0),
            counts.get(plaza.id, 0),
            no_holder_penalty_bp(state, data, plaza.id),  # PL-M6
            pressure.get(plaza.id, 0),  # PL-M5a
            rivals.get(plaza.id, 0),  # PL-M7a
        ).target
        estimate = (
            months_to_held(hold.control_bp, target, data.balance.territory) if hold.claim else None
        )
        out.append(
            PlazaStateView(
                plaza_id=plaza.id,
                holder=PLAYER,
                claim=hold.claim,
                contested=hold.contested,
                control_bp=hold.control_bp,
                control_target_bp=target,
                loyalty_bp=hold.loyalty_bp,
                tax_level=hold.tax_level,
                yield_cents=hold.yield_cents,
                upkeep_cents=hold.upkeep_cents,
                patronage_cents=hold.patronage_cents,
                unit_ids=terr.units_at(plaza.id),
                members=counts.get(plaza.id, 0),
                can_claim=False,
                months_to_held=estimate,
            )
        )
    return TerritoryView(home_plaza_id=terr.home_plaza_id, plazas=tuple(out))


def _hold(state: CoreState, data: GameData, plaza_id: int) -> tuple[Plaza, PlazaHold]:
    plaza = _plaza(data, plaza_id)
    hold = state.sub(Territory).hold(plaza.id)
    if hold is None:
        raise PlazaNotFoundError(f"{plaza.name} is unaligned: nothing to explain")
    return plaza, hold


def explain_control(state: CoreState, data: GameData, plaza_id: int) -> PlazaExplain:
    """The control target's terms (they add up to the target), with the plaza's control,
    the next month's drift before noise, the last month's change and the noise in it, and a
    claim's months-to-held range."""
    plaza, hold = _hold(state, data, plaza_id)
    terms = data.balance.territory
    view = org_view(state)
    weights, counts = weights_by_plaza(state, data, view)
    heat_terms = plaza_heat_terms(state, data, view).get(plaza.id)  # PL-M5a
    heat_bp = 0 if heat_terms is None else heat_terms.value(data.balance.heat)
    heat_band = band_name(data.balance.heat, heat_bp)
    rival = rival_pressure(state, data).get(plaza.id)  # PL-M7a
    ct = control_target(
        data,
        plaza,
        hold,
        weights.get(plaza.id, 0.0),
        counts.get(plaza.id, 0),
        no_holder_penalty_bp(state, data, plaza.id),  # PL-M6
        heat_pressure_bp(state, data, view).get(plaza.id, 0),  # PL-M5a
        0 if rival is None else rival.bp,  # PL-M7a
    )
    raw = (
        ct.base + ct.presence + ct.spending + ct.loyalty
        - ct.pressure - ct.no_holder - ct.heat - ct.rival
    )  # fmt: skip
    lines = [
        ExplainLine("Base", ct.base, "bp"),
        ExplainLine(
            f"Presence: {ct.members} working here, weight {ct.weight:.2f} of {ct.garrison:.2f}"
            " needed",
            ct.presence,
            "bp",
        ),
        ExplainLine("Upkeep", ct.spending, "bp"),
        ExplainLine("Local loyalty", ct.loyalty, "bp"),
        ExplainLine(f"Pressure ({plaza.kind})", -ct.pressure, "bp"),
    ]
    if ct.no_holder:  # PL-M6: beyond the plazas the leader holds directly, with no holder
        lines.append(ExplainLine("No plaza holder", -ct.no_holder, "bp"))
    lines.append(ExplainLine(f"Heat ({heat_band})", -ct.heat, "bp"))  # PL-M5a: by band
    if rival is not None:  # PL-M7a: the strongest rival next door, by its band
        lines.append(ExplainLine(f"Pressure from {rival.name} ({rival.band})", -ct.rival, "bp"))
    if raw != ct.target:  # the target is held within 0-100
        lines.append(ExplainLine("Held within 0-100", ct.target - raw, "bp"))
    notes = [
        ExplainLine("Control now", hold.control_bp, "bp"),
        ExplainLine(
            f"Next month's drift ({terms.control.drift_bp * 100 // BP}% of the gap)",
            drift(hold.control_bp, ct.target, terms.control.drift_bp),
            "bp",
        ),
        ExplainLine("Last month's change", hold.last_change_bp, "bp"),
        ExplainLine("of which local events", hold.last_noise_bp, "bp"),
    ]
    where = plaza_of_members(state.sub(Territory), view)  # PL-M10c
    if held := custody_note_bp(state, data, where, plaza.id):
        notes.append(ExplainLine(f"Presence includes {LEADER_IN_CUSTODY}, counted at", held, "bp"))
    spends: tuple[tuple[UnpaidKind, str], ...] = (("upkeep", "Upkeep"), ("patronage", "Patronage"))
    for kind, label in spends:  # PL-M10c
        short = state.sub(Books).unpaid_of(kind, plaza.id, state.turn - 1)
        if short:
            notes.append(
                ExplainLine(f"{label} not paid last month: dirty cash ran out", short, "cents")
            )
    if hold.claim:
        lo, hi = months_to_held(hold.control_bp, ct.target, terms)
        notes.append(ExplainLine("Held at control", terms.control.contest_clear_bp, "bp"))
        if lo is not None:
            notes.append(ExplainLine("Months to held, at the soonest", lo, "months"))
        if hi is not None:
            notes.append(ExplainLine("Months to held, at the latest", hi, "months"))
    elif hold.contested:
        notes.append(ExplainLine("Secure again at control", terms.control.contest_clear_bp, "bp"))
    else:
        notes.append(ExplainLine("Contested below control", terms.control.contest_below_bp, "bp"))
    return PlazaExplain(plaza.id, "control", ct.target, "bp", tuple(lines), tuple(notes))


def explain_yield(state: CoreState, data: GameData, plaza_id: int) -> PlazaExplain:
    """The month's tax at the plaza's current control: the tax base times the level, the
    control share and, when contested, the contested share (they multiply to the yield, in
    whole cents rounded down). A claim pays none."""
    plaza, hold = _hold(state, data, plaza_id)
    yb = yield_breakdown(data, plaza, hold)
    terms = data.balance.territory
    home = f", home ground {terms.start_tax_bp // 100}%" if plaza.key == terms.start_plaza else ""
    lines = [
        ExplainLine(
            f"Tax base ({plaza.kind}, trade {plaza.trade_bp // 100}%{home})",
            yb.tax_base_cents,
            "cents",
        ),
        ExplainLine(f"Tax level: {hold.tax_level}", yb.level_bp, "bp"),
        ExplainLine("Control", yb.control_bp, "bp"),
        ExplainLine("Contested" if hold.contested else "Not contested", yb.contested_bp, "bp"),
    ]
    notes = [
        ExplainLine("Upkeep a month", hold.upkeep_cents, "cents"),
        ExplainLine("Patronage a month", hold.patronage_cents, "cents"),
        ExplainLine(
            "Loyalty target from the tax level", terms.tax_levels[hold.tax_level].loyalty_bp, "bp"
        ),
        ExplainLine("Loyalty target", loyalty_target(data, plaza, hold).target, "bp"),
    ]
    if hold.claim:
        notes.insert(0, ExplainLine("A claim pays no tax until held", 0, "cents"))
    return PlazaExplain(plaza.id, "yield", yb.yield_cents, "cents", tuple(lines), tuple(notes))
