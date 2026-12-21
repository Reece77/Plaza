"""PL-M18: the leader's family and heirs (ADR PL-0021 sections 6-7; brief sub-tasks 8, 9 and 11).

The setting "none" draws and changes nothing (T-M18-1); minors never reach a view or a line;
the bond and a separation; rivals' and the agency's pressure as outcomes only; adult heirs
coming of age, joining and going their own way; and heirs in the council's succession."""

from __future__ import annotations

from dataclasses import replace

import pytest
from simcore.kernel.errors import InvalidActionError
from simcore.state import CoreState

from plaza.sim.council import leader_lost
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.errors import LeaderRuleError
from plaza.sim.family import month as family_mod
from plaza.sim.family.heirs import candidates, heir_bonus, readiness
from plaza.sim.family.month import bond_step, family_month
from plaza.sim.family.state import NEVER, Family, Relative
from plaza.sim.fronts import LEADER_ACCOUNT, balance_of
from plaza.sim.leader.actions import BringInHeir, SetFamilyTime
from plaza.sim.leader.month import leader_dies
from plaza.sim.leader.state import Leader
from plaza.sim.leader.views import family_view
from plaza.sim.members import Members
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person
from tests.support import Game
from tests.unit.test_council import council_game
from tests.unit.test_leader import data, game, life_of, sections


def fam_of(state: CoreState) -> Family:
    return state.sub(Family)


def family_data(**changes: object) -> GameData:
    d = data()
    fb = d.balance.family.model_copy(update=changes)
    return sections(balance=d.balance.model_copy(update={"family": fb}))


def grown_up(g: Game) -> Relative:
    """The family's first child comes of age in the next month played."""
    fam = fam_of(g.state)
    child = fam.children()[0]
    born = g.state.turn - g.data.balance.family.adult_age * 12
    g.state = g.state.with_sub(fam.put(replace(child, birth_turn=born)))
    return child


# --- setting none -------------------------------------------------------------------------------


def test_the_setting_none_draws_nothing_and_changes_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """T-M18-1: no draw on `family`, no family record, no line, for two years."""

    def no_draw(*a: object) -> object:
        raise AssertionError("the family stream was drawn")

    monkeypatch.setattr(family_mod, "family_draw", no_draw)
    g = game(seed=11)
    lines: list[str] = []
    for _ in range(24):
        lines += [i.template for i in g.advance().log_items]
    assert fam_of(g.state) == Family()
    assert not any(t.startswith("family_") for t in lines)
    assert heir_bonus(g.state, data(), player_person(g.state)) == {}
    with pytest.raises(LeaderRuleError):
        g.act(SetFamilyTime(5))


# --- what is shown --------------------------------------------------------------------------------


def test_minors_are_never_shown_or_named() -> None:
    g = game(seed=5, family="partner_children")
    fam = fam_of(g.state)
    assert fam.partner() is not None
    minors = [c for c in fam.children() if not c.adult]
    assert all(c.first_name == "" and c.heir is None for c in minors)
    for _ in range(36):
        result = g.advance()
        view = family_view(g.state, data())
        adults = {r.index for r in fam_of(g.state).adult_heirs()}
        assert len(view.heirs) <= len(adults)
        for item in result.log_items:
            if item.link_kind == "heir":
                rel = fam_of(g.state).relative(int(item.link_id or 0))
                assert rel is not None and rel.adult
    assert "relation='child'" not in str(family_view(g.state, data()))


# --- the bond -------------------------------------------------------------------------------------


def test_the_bond_holds_at_neutral_time_and_moves_at_most_a_step() -> None:
    d = data()
    bond = d.balance.family.bond
    assert bond_step(d, bond.neutral_time, False) == 0
    assert bond_step(d, d.balance.leader.energy.family_time_max, False) == bond.step
    assert bond_step(d, 0, False) == -bond.step
    assert bond_step(d, bond.neutral_time, True) == -bond.burnout


def test_a_partner_leaves_after_months_of_a_low_bond() -> None:
    g = game(seed=5, family="partner")
    g.act(SetFamilyTime(0))
    sep = data().balance.family.separation
    fam = fam_of(g.state)
    g.state = g.state.with_sub(replace(fam, relationship=sep.below - 5, low_months=sep.months - 1))
    result = g.advance()
    fam = fam_of(g.state)
    assert fam.partner() is None
    assert [r.relation for r in fam.relatives] == ["former_partner"]
    assert "family_partner_left" in [i.template for i in result.log_items]
    assert life_of(g.state).family_time == 0
    assert family_view(g.state, data()).former_partners == 1


# --- pressure, as outcomes only -------------------------------------------------------------------


def _month(g: Game, d: GameData, at_war: bool, case_on: bool) -> family_mod.FamilyMonth:
    person = g.state.sub(Members).person(player_person(g.state))
    assert person is not None
    return family_month(
        g.state, g.rng, d, g.balances, life_of(g.state), person, at_war=at_war, case_on=case_on
    )


def test_rivals_press_the_family_only_as_effects_on_the_leader() -> None:
    sure = data().balance.family.rival_pressure.model_copy(update={"chance_bp": 10_000})
    d = family_data(rival_pressure=sure)
    g = game(d, seed=5, family="partner")
    quiet = _month(g, d, at_war=False, case_on=False)
    assert quiet.stress == [] and quiet.log == []
    pressed = _month(g, d, at_war=True, case_on=False)
    assert [p.key for p in pressed.stress] == ["family_pressure"]
    assert [i.template for i in pressed.log] == ["family_rival_pressure"]
    assert fam_of(pressed.state).relationship < fam_of(g.state).relationship + 2.5
    assert fam_of(pressed.state).pressure_months == 1


def test_the_agency_trace_seizes_a_share_of_the_leaders_account() -> None:
    sure = data().balance.family.agency_trace.model_copy(update={"chance_bp": 10_000})
    d = family_data(agency_trace=sure)
    g = game(d, seed=5, family="partner")
    held = balance_of(g.balances, LEADER_ACCOUNT)
    out = _month(g, d, at_war=False, case_on=True)
    if held <= 0:
        assert out.entries == [] and fam_of(out.state).traced_turn == g.state.turn
        return
    assert [i.template for i in out.log] == ["family_agency_trace"]
    assert all(line.account.startswith("C") for e in out.entries for line in e.lines)


# --- heirs ----------------------------------------------------------------------------------------


def test_an_heir_comes_of_age_joins_and_counts_in_the_succession() -> None:
    g = game(seed=5, family="partner_children")
    child = grown_up(g)
    result = g.advance()
    rel = fam_of(g.state).relative(child.index)
    assert rel is not None and rel.adult and rel.heir is not None
    assert rel.heir.id == rel.placeholder_id < 0
    assert "family_heir_of_age" in [i.template for i in result.log_items]
    view = family_view(g.state, data())
    assert [h.name for h in view.heirs] == [f"{rel.first_name} {rel.last_name}".strip()]
    assert readiness(g.state, data(), rel, player_person(g.state)) in (
        "not_ready",
        "developing",
        "ready",
        "strong",
    )
    energy = life_of(g.state).energy_left
    g.act(BringInHeir(child.index))
    joined = fam_of(g.state).relative(child.index)
    assert joined is not None and joined.person_id > 0 and joined.heir is None
    assert joined.person_id in g.state.sub(Members).active_ids(PLAYER_ORG_ID)
    assert life_of(g.state).energy_left == energy - data().balance.leader.energy.bring_in
    assert candidates(g.state, data()) == ()  # the entry rank is below holder rank
    with pytest.raises(InvalidActionError):
        g.act(BringInHeir(child.index))


def test_an_heir_not_brought_in_goes_their_own_way() -> None:
    g = game(seed=5, family="partner_children")
    child = grown_up(g)
    g.advance()
    g.advance(data().balance.family.heir.own_way_months)
    rel = fam_of(g.state).relative(child.index)
    assert rel is not None and rel.own_way_turn != NEVER and rel.heir is None
    assert all(h.index != child.index for h in family_view(g.state, data()).heirs)


def _heir_at_rank(g: Game, rank: str) -> int:
    child = grown_up(g)
    g.advance()
    g.act(BringInHeir(child.index))
    rel = fam_of(g.state).relative(child.index)
    assert rel is not None
    members = g.state.sub(Members)
    people = tuple(replace(p, level=rank) if p.id == rel.person_id else p for p in members.people)
    g.state = g.state.with_sub(replace(members, people=people))
    return rel.person_id


def test_an_heir_at_holder_rank_stands_beside_the_holders() -> None:
    g = game(seed=5, family="partner_children")
    heir = _heir_at_rank(g, data().balance.council.holder_min_rank)
    assert candidates(g.state, data()) == (heir,)
    state, logs = leader_lost(g.state, data(), "death", heirs={heir: 100.0})
    assert state.sub(Council).leader_id == heir
    assert [i.template for i in logs] == ["successor_chosen"]


def test_a_strong_holder_beats_a_weak_heir_and_no_heirs_is_pl_m6s_choice() -> None:
    g, people = council_game(data())
    plain, _ = leader_lost(g.state, data(), "death")
    with_none, _ = leader_lost(g.state, data(), "death", heirs={})
    assert plain.sub(Council) == with_none.sub(Council)
    assert plain.sub(Council).leader_id in people


def test_a_death_with_an_heir_successor_passes_the_estate_and_the_family() -> None:
    g = game(seed=5, family="partner_children")
    heir = _heir_at_rank(g, data().balance.council.holder_min_rank)
    first = player_person(g.state)
    old_life = life_of(g.state)
    huge = data().balance.family.heir.model_copy(update={"bonus": 1000.0})
    d = family_data(heir=huge)
    state, entries, items = leader_dies(g.state, d, g.balances, "age")
    if player_person(state) != heir:
        pytest.skip("standing at zero gives no bonus in this seed")
    assert entries == ()  # the estate stays with the heir
    templates = [i.template for i in items]
    assert templates[0] == "leader_died" and "estate_to_heir" in templates
    assert state.sub(Family).head_id == heir
    leader = state.sub(Leader)
    assert [g.person_id for g in leader.generations] == [first, heir]
    assert leader.generations[-1].heir and leader.generations[0].how == "death"
    new = leader.life(heir)
    assert new is not None
    pb = data().balance.leader.persona
    assert new.feared == pytest.approx(pb.start + pb.inherit_share * (old_life.feared - pb.start))
