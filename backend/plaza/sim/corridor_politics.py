"""Politics across regions, once one is entered (PL-M14; ADR PL-0015): war far from home, the
producers as neighbours, and rivals' offers of alliance to the player.

- **Projection.** A side fighting outside its home plaza's region has its members' weight
  multiplied by `projection.away_bp`, or by `port_bp` while it holds a plaza that a join links
  to that region (the plaza fought over does not count). With every plaza in one region, as in
  v1, there is no factor.
- **Producers.** Until the Andean region is entered an offer is PL-M7c's. After it, each offer
  (whose four draws never change) is scaled by the share of its country's cultivation
  districts the producer holds and by the country's yearly cultivation index; a producer with
  no plaza is gone, and part of its supply passes to the others. One at war with the player,
  or whose relation has fallen to `refuse_relation`, makes no offer; the price moves with the
  relation.
- **Offers of alliance.** Each January an active rival with a relation of `offer_relation` or
  better with the player (shared enemies counted as PL-0010 does) may offer one, on row 47 with
  key 0. It lapses after `open_months`; `answer_alliance` accepts or declines it.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.log import LogItem, inbox_item
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.conflict_state import Conflict
from plaza.sim.corridors import corridor_gen, region_of
from plaza.sim.corridors_data import BP
from plaza.sim.corridors_state import AllianceOffer, Corridors
from plaza.sim.data_models import GameData
from plaza.sim.imports_state import Imports, Offer, Producer
from plaza.sim.rivals_state import PRODUCER, Rival, Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory_state import Territory

DIPLOMACY_KEY: Final = 0  # tunable-exempt: row 47's key for alliance offers (no region is 0)
CULTIVATION: Final = "district"  # the plaza kind a producer's supply comes from
RELATION_SCALE: Final = 100  # tunable-exempt: relations run from -100 to 100
INDEX_BASE: Final = 100  # tunable-exempt: the cultivation index in 2016
COUNTRY_CODES: Final = {"Colombia": "CO", "Peru": "PE", "Bolivia": "BO"}


# --- war far from home --------------------------------------------------------------------------


def projection_bp(state: CoreState, data: GameData, org_id: int, plaza_id: int) -> int:
    """The factor on a side's members fighting over a plaza (module docstring)."""
    if not state.sub(Corridors).entered:
        return BP
    where = region_of(data, plaza_id)
    if org_id == PLAYER_ORG_ID:
        terr = state.sub(Territory)
        home, held = terr.home_plaza_id, set(terr.held_ids())
    else:
        rival = state.sub(Rivals).rival(org_id)
        if rival is None:
            return BP
        home, held = rival.home_plaza_id, set(rival.held_ids())
    if region_of(data, home) == where:
        return BP
    terms = data.balance.corridors.projection
    for p in sorted(held - {plaza_id}):
        if region_of(data, p) == where:
            crosses = any(region_of(data, n) != where for n in data.regions.neighbours(p))
        else:
            crosses = any(region_of(data, n) == where for n in data.regions.neighbours(p))
        if crosses:
            return terms.port_bp
    return terms.away_bp


# --- the producers on the map -------------------------------------------------------------------


def producer_rival(state: CoreState, producer_id: int) -> Rival | None:
    """The producer's organisation, once its region is entered."""
    return next(
        (r for r in state.sub(Rivals).rivals if r.kind == PRODUCER and r.ordinal == producer_id),
        None,
    )


def _districts(state: CoreState, data: GameData, producer: Producer, rival: Rival) -> int:
    """The share of its country's cultivation districts a producer holds, in bp."""
    country = COUNTRY_CODES[producer.region]
    mine = {p.id for p in data.world.plazas if p.country == country and p.kind == CULTIVATION}
    return BP * len(mine.intersection(rival.held_ids())) // max(1, len(mine))


def _cultivation(state: CoreState, data: GameData, producer: Producer, turn: int) -> int:
    """The country's cultivation index for the year of `turn`: the first year's before the
    series starts, the last year's after it ends."""
    series = data.balance.corridors.producers.cultivation[producer.region]
    year = turn_to_ym(turn, state.meta.start_ym)[0]
    return series[min(max(year, min(series)), max(series))]


def producer_gone(state: CoreState, producer_id: int) -> bool:
    rival = producer_rival(state, producer_id)
    return rival is not None and (not rival.active or not rival.held_ids())


def producer_at_war(state: CoreState, producer_id: int) -> bool:
    rival = producer_rival(state, producer_id)
    return rival is not None and state.sub(Conflict).at_war(PLAYER_ORG_ID, rival.id) is not None


def producer_hostile(state: CoreState, data: GameData, producer_id: int) -> bool:
    rival = producer_rival(state, producer_id)
    line = data.balance.corridors.producers.refuse_relation
    return rival is not None and rival.relation(PLAYER_ORG_ID) <= line


def landed_offer(
    state: CoreState, data: GameData, producer: Producer, offer: Offer | None
) -> Offer | None:
    """The producer's offer once its region is entered; `offer` itself until then. No draw."""
    rival = producer_rival(state, producer.id)
    if offer is None or rival is None:
        return offer
    if (
        producer_gone(state, producer.id)
        or producer_at_war(state, producer.id)
        or producer_hostile(state, data, producer.id)
    ):
        return None
    terms = data.balance.corridors.producers
    everyone = state.sub(Imports).producers
    gone = [p for p in everyone if producer_gone(state, p.id)]
    index = _cultivation(state, data, producer, offer.turn)
    share = _districts(state, data, producer, rival)
    passed = sum(_cultivation(state, data, p, offer.turn) for p in gone) * terms.passed_on_bp
    scale = index * share + passed // max(1, len(everyone) - len(gone))
    lots = offer.lots * scale // (BP * INDEX_BASE)
    if lots <= 0:
        return None
    step = rival.relation(PLAYER_ORG_ID) * terms.relation_price_bp // RELATION_SCALE
    return replace(offer, lots=lots, price_cents=offer.price_cents * (BP - step) // BP)


# --- offers of alliance -------------------------------------------------------------------------


def alliance_offers_month(
    state: CoreState, rng: RngFactory, data: GameData
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """Offers past their last month, or that can no longer be taken, lapse; each January the
    rivals that would ally with the player may offer (module docstring)."""
    from plaza.sim.conflict import alliance_refusal, shared_enemies

    corridors = state.sub(Corridors)
    if not corridors.entered or not data.balance.conflict.enabled:
        return state, ()
    terms, turn = data.balance.corridors.diplomacy, state.turn
    logs: list[LogItem] = []
    offers = []
    for o in corridors.offers:
        if o.until_turn < turn or not _can_take(state, o.rival_id):
            logs.append(_item(turn, "alliance_offer_lapsed", o.rival_id, state))
        else:
            offers.append(o)
    if turn_to_ym(turn, state.meta.start_ym)[1] == 1:
        gen = corridor_gen(rng, turn, DIPLOMACY_KEY)
        have = {o.rival_id for o in offers}
        bonus = data.balance.conflict.alliance.shared_enemy_bonus
        for rival in state.sub(Rivals).active():
            u = float(gen.random())  # one a rival, whatever comes of it
            if rival.id in have or not _can_take(state, rival.id):
                continue
            if alliance_refusal(state, data, PLAYER_ORG_ID, rival.id) == "betrayed":
                continue
            score = rival.relation(PLAYER_ORG_ID) + bonus * shared_enemies(
                state, PLAYER_ORG_ID, rival.id
            )
            if score < terms.offer_relation or u * BP >= terms.offer_bp:
                continue
            offers.append(AllianceOffer(rival.id, turn, turn + terms.open_months))
            logs.append(_item(turn, "alliance_offered", rival.id, state))
    offers.sort(key=lambda o: o.rival_id)
    return state.with_sub(replace(corridors, offers=tuple(offers))), tuple(logs)


def _can_take(state: CoreState, rival_id: int) -> bool:
    rival, conflict = state.sub(Rivals).rival(rival_id), state.sub(Conflict)
    return (
        rival is not None
        and rival.active
        and conflict.allied(PLAYER_ORG_ID, rival_id) is None
        and conflict.at_war(PLAYER_ORG_ID, rival_id) is None
    )


def _item(turn: int, template: str, rival_id: int, state: CoreState) -> LogItem:
    rival = state.sub(Rivals).rival(rival_id)
    name = "A rival" if rival is None else rival.name
    return inbox_item(
        turn, PLAYER_ORG_ID, template, link_kind="rival", link_id=rival_id, rival=name
    )


def answer_offer(
    state: CoreState, data: GameData, rival_id: int, accept: bool
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """The player's answer to a rival's offer. Declining costs nothing."""
    from plaza.sim.conflict import form_alliance
    from plaza.sim.errors import ConflictRuleError

    corridors = state.sub(Corridors)
    offer = corridors.offer_from(rival_id)
    if offer is None or not _can_take(state, rival_id):
        raise ConflictRuleError(f"rival {rival_id} has made no offer of alliance")
    state = state.with_sub(corridors.drop_offer(rival_id))
    if not accept:
        return state, (_item(state.turn, "alliance_offer_declined", rival_id, state),)
    state, _alliance, item = form_alliance(state, data, PLAYER_ORG_ID, rival_id)
    return state, (item,)
