"""PL-M3a's seeded tests: the territory's draws on row 23 `plaza` replay and are independent
plaza by plaza; appending the plazas as areas moves no earlier draw (PL-M1a decision 2)."""

from __future__ import annotations

from dataclasses import replace

from simcore.people.generator import generate_person
from simcore.people.reveal import new_reveal_state, reveal_keys

from plaza.sim.data_models import GameData, PeopleTables
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.org_actions import apply_action as org_action
from plaza.sim.streams import rng_factory
from plaza.sim.structure import org_view
from plaza.sim.territory import territory_month
from plaza.sim.territory_actions import AssignUnit, SetPlazaSpending
from plaza.sim.territory_actions import apply_action as terr_action
from plaza.sim.territory_state import Territory
from tests.support import play_from, started


def _claiming(data: GameData, seed: int, plaza_id: int | None) -> object:
    state = org_action(started(data, seed), CreateUnit("crew", "North"), data)
    for pid in (8, 9):
        state = org_action(state, MoveMember(pid, 1), data)
    if plaza_id is not None:
        state, _ = terr_action(state, AssignUnit(1, plaza_id), data)
    return state


def test_same_seed_same_actions_same_territory(data: GameData) -> None:
    a = play_from(_claiming(data, 3, 1), data, 18)  # type: ignore[arg-type]
    b = play_from(_claiming(data, 3, 1), data, 18)  # type: ignore[arg-type]
    assert a.sub(Territory) == b.sub(Territory)
    c = play_from(_claiming(data, 4, 1), data, 18)  # type: ignore[arg-type]
    assert c.sub(Territory) != a.sub(Territory)


def test_a_plazas_draws_do_not_change_when_another_is_claimed(data: GameData) -> None:
    """The home plaza's noise is keyed by its id alone: claiming Culiacán changes the members
    working home (so its target), not the noise it draws."""
    base = started(data, 5)
    other = _claiming(data, 5, 1)
    one = territory_month(base, rng_factory(5), data, org_view(base))
    two = territory_month(other, rng_factory(5), data, org_view(other))  # type: ignore[arg-type]
    home_one = one.state.sub(Territory).hold(4)
    home_two = two.state.sub(Territory).hold(4)
    assert home_one is not None and home_two is not None
    assert home_one.last_noise_bp == home_two.last_noise_bp


def test_spending_draws_nothing(data: GameData) -> None:
    state = started(data, 6)
    spent, _ = terr_action(state, SetPlazaSpending(4, 10_000, 10_000), data)
    one = territory_month(state, rng_factory(6), data, org_view(state))
    two = territory_month(spent, rng_factory(6), data, org_view(spent))
    h1, h2 = one.state.sub(Territory).hold(4), two.state.sub(Territory).hold(4)
    assert h1 is not None and h2 is not None and h1.last_noise_bp == h2.last_noise_bp


def _no_areas(data: GameData) -> PeopleTables:
    tables = PeopleTables(data)
    tables.area_keys = ()
    return tables


def test_appending_the_plazas_as_areas_moves_no_earlier_draw(data: GameData) -> None:
    """The same person drawn with and without the 24 areas: every attribute but familiarity is
    identical, and the reveal's offsets for the earlier records are identical (TST ADR-0013's
    append rule; sim-core's jumped familiarity sub-stream)."""
    rng = rng_factory(11)
    with_areas, without = data.people, _no_areas(data)
    flat = data.balance.model_copy(
        update={
            "people": data.balance.people.model_copy(
                update={
                    "levels": {
                        k: v.model_copy(update={"home_familiarity": None})
                        for k, v in data.balance.people.levels.items()
                    }
                }
            )
        }
    )
    for n, (role, rank) in enumerate((("enforcer", "member"), ("courier", "associate"))):
        args = dict(person_id=50 + n, city="producing_region", name_pool="latin_america")
        a = generate_person(
            rng.stream(0, "people_gen", 9, n),
            with_areas,
            data.balance,
            0,
            data.roles.role(role),
            rank,
            home_area="sierra_sinaloa",
            **args,  # type: ignore[arg-type]
        )
        b = generate_person(
            rng.stream(0, "people_gen", 9, n),
            without,
            flat,
            0,
            data.roles.role(role),
            rank,
            home_area=None,
            **args,  # type: ignore[arg-type]
        )
        assert len(a.familiarity.items) == 24 and b.familiarity.items == ()
        assert replace(a, familiarity=b.familiarity, familiarity_peak=b.familiarity_peak) == b
        ra = new_reveal_state(
            observer_id=1, person=a, turn=0, rng=rng, data=with_areas, balance=data.balance
        )
        rb = new_reveal_state(
            observer_id=1, person=b, turn=0, rng=rng, data=without, balance=data.balance
        )
        assert ra.attributes[: len(rb.attributes)] == rb.attributes
        assert len(reveal_keys(with_areas)) == len(reveal_keys(without)) + 24
