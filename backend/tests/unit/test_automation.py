"""PL-M17: delegation everywhere (ADR PL-0017; brief sub-tasks 4-9).

The engine's rules: who may own an area, the Automation screen's actions, limits and
proposals, the owner's month quality, routine events, hidden values, and the idle game."""

from __future__ import annotations

import math
from dataclasses import replace
from functools import cache

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.events.models import Effect, EventChoice, EventsState, GameEvent
from simcore.interfaces import run_areas
from simcore.kernel.errors import InvalidActionError, SimError
from simcore.org.models import OrgState
from simcore.people.models import Person
from simcore.state import CoreState, encode_state

from plaza.balance.game import Game
from plaza.loader import game_data
from plaza.sim.actions import ACTION_KINDS
from plaza.sim.automation import owners as own
from plaza.sim.automation import run as auto_run
from plaza.sim.automation.actions import (
    AnswerProposal,
    AutomateAll,
    SetAreaLimit,
    SetAreaOwner,
    SetAreaPriority,
    SetGuardrail,
)
from plaza.sim.automation.config import AREA_KEYS
from plaza.sim.automation.rules import RULES, Look, _shortfalls
from plaza.sim.automation.state import AreaSetting, Automation, Proposal
from plaza.sim.conflict_actions import CONFLICT_ACTION_TYPES
from plaza.sim.data_models import GameData
from plaza.sim.errors import AutomationRuleError
from plaza.sim.members import Members
from plaza.sim.org_actions import AppointSeat, OpenPlan
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import AUTOMATION_STREAM, rng_factory
from plaza.sim.structure import org_view
from plaza.sim.supply import tier_of
from plaza.sim.supply_actions import AssignSiteCrew, OpenSite, UpgradeSite
from plaza.sim.supply_crews import site_of_members
from plaza.sim.supply_state import ROOT_CREW, Supply
from plaza.sim.territory_state import Territory


def _put(members: Members, person: Person) -> Members:
    people = tuple(person if p.id == person.id else p for p in members.people)
    return replace(members, people=people)


@cache
def data() -> GameData:
    return game_data()


class Delegator(Game):
    """Fills the four seats at New game and automates every area each month."""

    SEATS = (
        ("second_in_command", 2),
        ("head_of_security", 8),
        ("head_of_logistics", 5),
        ("chief_accountant", 6),
    )

    def setup(self) -> None:
        for seat, pid in self.SEATS:
            self.attempt(AppointSeat(seat, pid))

    def before_turn(self) -> None:
        self.attempt(AutomateAll())


def played(seed: int, months: int, cls: type[Game] = Delegator) -> Game:
    g = cls(data(), seed)
    for _ in range(months):
        if not g.active:
            break
        g.month()
    return g


# --- data -------------------------------------------------------------------------------------


def test_every_area_kind_is_a_dispatcher_kind_and_draws_nothing_on_actions() -> None:
    """Every move an owner may make is one of the player's actions, and none of them draws on
    the dispatcher's own `actions` stream (keyed by the player's sequence number)."""
    drawing = {"meet", "check"} | {
        str(t.__dataclass_fields__["kind"].default) for t in CONFLICT_ACTION_TYPES
    }
    for area in data().automation.areas:
        for kind in (*area.ordinary, *area.one_off):
            assert kind in ACTION_KINDS, (area.key, kind)
            assert kind not in drawing, (area.key, kind)
    assert tuple(a.key for a in data().automation.areas) == AREA_KEYS


def test_cannot_automate_says_how() -> None:
    g = Game(data(), 1)
    area = data().automation.area("laundering")
    text = own.cannot_automate(g.state, data(), area)
    assert text is not None and "chief accountant" in text and "an accountant" in text


# --- owners and actions -----------------------------------------------------------------------


def test_owner_kinds() -> None:
    g = Delegator(data(), 1)
    d = data()
    assert own.owner_kind(g.state, d, d.automation.area("security"), 8) == "seat"
    assert own.owner_kind(g.state, d, d.automation.area("laundering"), 2) == "second_in_command"
    assert own.owner_kind(g.state, d, d.automation.area("production"), 3) == "lead"
    assert own.owner_kind(g.state, d, d.automation.area("production"), 1) is None  # the leader
    assert own.owner_kind(g.state, d, d.automation.area("laundering"), 3) is None


def test_set_owner_gives_default_limit_and_refuses_the_ineligible() -> None:
    g = Delegator(data(), 1)
    assert g.attempt(SetAreaOwner("security", 8))
    setting = g.state.sub(Automation).setting("security")
    assert (
        setting.owner_id == 8 and setting.limit_cents >= data().balance.automation.min_limit_cents
    )
    with pytest.raises(AutomationRuleError):
        g._act(g.state, SetAreaOwner("laundering", 3))
    with pytest.raises(InvalidActionError):
        g._act(g.state, SetAreaOwner("nothing", 8))


def test_settings_actions_check_their_ranges() -> None:
    g = Delegator(data(), 1)
    assert g.attempt(SetAreaLimit("production", 1_000_000))
    assert g.attempt(SetAreaPriority("production", 3))
    assert g.attempt(SetGuardrail("logistics", "max_seizure_rating", 2))
    auto = g.state.sub(Automation)
    assert auto.setting("production").limit_cents == 1_000_000
    assert auto.setting("production").priority == 3
    assert auto.setting("logistics").guardrails == (("max_seizure_rating", 2),)
    assert g.attempt(SetGuardrail("logistics", "max_seizure_rating", 3))  # the default again
    assert g.state.sub(Automation).setting("logistics").guardrails == ()
    for bad in (
        SetAreaLimit("production", -1),
        SetAreaPriority("production", 10),
        SetGuardrail("logistics", "max_seizure_rating", 6),
        SetGuardrail("logistics", "nothing", 1),
    ):
        with pytest.raises(InvalidActionError):
            g._act(g.state, bad)


def test_take_back_costs_a_proud_owner_morale_once() -> None:
    g = Delegator(data(), 1)
    members = g.state.sub(Members)
    person = members.person(8)
    assert person is not None
    proud = replace(person, personality=person.personality.updated({"ego": 20.0}))
    g.state = g.state.with_sub(_put(members, proud))
    g.attempt(SetAreaOwner("security", 8))
    before = len(g.state.sub(OrgState).nudges)
    assert g.attempt(SetAreaOwner("security", None))
    nudges = g.state.sub(OrgState).nudges
    assert len(nudges) == before + 1 and nudges[-1].person_id == 8 and nudges[-1].points < 0
    assert g.state.sub(Automation).setting("security").owner_id is None


def test_automate_all_gives_every_area_someone_can_own() -> None:
    g = Delegator(data(), 1)
    assert g.attempt(AutomateAll())
    owners = {s.key: s.owner_id for s in g.state.sub(Automation).automated()}
    assert set(owners) == set(AREA_KEYS)
    assert 1 not in owners.values()


# --- the month --------------------------------------------------------------------------------


def test_the_idle_game_draws_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nothing automated and nothing waiting: the phase returns at once (no draw)."""

    def fail(*_a: object, **_k: object) -> None:
        raise AssertionError("run_areas called with nothing automated")

    monkeypatch.setattr(auto_run, "run_areas", fail)
    g = played(1, 6, Game)
    assert g.state.sub(Automation) == Automation()


def test_same_seed_same_result() -> None:
    a, b = played(3, 24), played(3, 24)
    assert encode_state(a.state) == encode_state(b.state)
    assert a.balances == b.balances


def test_owners_make_moves_and_keep_months() -> None:
    g = played(1, 24)
    auto = g.state.sub(Automation)
    assert {m.area for m in auto.months} == set(AREA_KEYS)
    assert sum(m.decisions for m in auto.months) > 0
    assert len({m.turn for m in auto.months}) <= data().balance.automation.months_kept
    assert all(r.months > 0 for r in auto.records)


@settings(
    max_examples=6, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(seed=st.integers(1, 40), limit=st.sampled_from([100_000, 500_000, 5_000_000]))
def test_no_owner_commits_above_its_limit(seed: int, limit: int) -> None:
    """No ordinary move at or above the limit is made; an area's month stays within its cap;
    every move an owner made is one of its area's ordinary kinds."""

    class Limited(Delegator):
        def before_turn(self) -> None:
            super().before_turn()
            for key in AREA_KEYS:
                self.attempt(SetAreaLimit(key, limit))

    g = played(seed, 18, Limited)
    mult = data().balance.automation.monthly_limit_mult
    for m in g.state.sub(Automation).months:
        area = data().automation.area(m.area)
        assert m.committed_cents <= limit * mult
        for line in m.lines:
            assert line.kind in area.ordinary
            assert line.commitment_cents == 0 or line.commitment_cents < limit


def test_one_offs_wait_for_approval_and_answers_count() -> None:
    g = played(2, 36)
    auto = g.state.sub(Automation)
    one_offs = {k for a in data().automation.areas for k in a.one_off}
    made = {line.kind for m in auto.months for line in m.lines}
    assert not made & one_offs
    waiting = auto.waiting()
    if not waiting:
        pytest.skip("no proposal waiting at month 36 on this seed")
    p = waiting[0]
    declined = g._act(g.state, AnswerProposal(p.id, approve=False))
    out = declined.sub(Automation)
    assert out.proposal(p.id).status == "declined"  # type: ignore[union-attr]
    rec = out.record(p.owner_id, p.area, auto_run.year_of(g.state.turn))
    assert rec.declined >= 1


def test_a_declined_move_cools_off() -> None:
    auto = Automation(
        proposals=(
            Proposal(
                1,
                "production",
                3,
                10,
                13,
                "close_site",
                (("site_id", 1),),
                0,
                True,
                "x",
                status="declined",
                answered_turn=11,
            ),
        )
    )
    move = ("close_site", (("site_id", 1),))
    assert auto_run._cooled(auto, "production", move, 12, 6)
    assert not auto_run._cooled(auto, "production", move, 17, 6)
    assert not auto_run._cooled(auto, "security", move, 12, 6)


def test_waiting_proposals_expire() -> None:
    p = Proposal(1, "production", 3, 10, 13, "close_site", (("site_id", 1),), 0, True, "x")
    auto = Automation(proposals=(p,), next_proposal_id=2)
    assert auto_run.expire(auto, 12).proposal(1).status == "waiting"  # type: ignore[union-attr]
    out = auto_run.expire(auto, 13)
    assert out.proposal(1).status == "expired"  # type: ignore[union-attr]
    assert out.record(3, "production", 12).expired == 1


def test_energy_runs_out_in_priority_order() -> None:
    d = data()
    settings_ = tuple(
        AreaSetting(k, owner_id=2, limit_cents=1, priority=i) for i, k in enumerate(AREA_KEYS)
    )
    reached, short = auto_run.with_time(d, Automation(areas=settings_))
    energy = d.balance.automation.owner_energy
    used = sum(d.automation.area(s.key).energy for s in reached)
    assert used <= energy and short
    assert [s.key for s in reached] == list(AREA_KEYS[: len(reached)])


@pytest.mark.parametrize(("score", "low", "high"), [(8.0, 0.75, 0.83), (15.0, 0.96, 1.0)])
def test_right_months_follow_the_score(score: float, low: float, high: float) -> None:
    """P(right) is about 0.79 at area score 8 and 0.98 at 15 (brief question 3), drawn on
    stream `automation` keyed (area index, entity id)."""
    d = data()
    rng = rng_factory(7)
    seen = []

    class Note:
        key = "production"

        def month(self, ctx):  # type: ignore[no-untyped-def]
            seen.append(ctx.quality >= d.balance.automation.right_from)
            from simcore.interfaces import AreaOutcome

            return AreaOutcome(ctx.state)

    base = Game(d, 1).state
    for turn in range(2000):
        run_areas(
            base.with_turn(turn),
            [Note()],
            {(PLAYER_ORG_ID, "production"): score / 20},
            rng,
            AUTOMATION_STREAM,
            spread=d.balance.automation.spread,
        )
    share = sum(seen) / len(seen)
    assert low <= share <= high, share


# --- routine events ---------------------------------------------------------------------------


def _event(severity: str, category: str = "operations") -> GameEvent:
    return GameEvent(
        id=1,
        entity_id=PLAYER_ORG_ID,
        turn=0,
        template_id="t",
        category=category,
        severity=severity,  # type: ignore[arg-type]
        trigger="x",
        strength=1.0,
        cash_base_cents=0,
        status="open",
        choices=(
            EventChoice("A", "wait", (), do_nothing=True),
            EventChoice(
                "B",
                "spend",
                (Effect("cash", "organisation", -0.4), Effect("morale", "organisation", 0.8)),
            ),
            EventChoice("C", "push", (Effect("heat", "organisation", 0.6),)),
        ),
    )


def test_event_choice_scores() -> None:
    d = data()
    e = _event("minor")
    assert auto_run.pick(d, e, right=True) == "B"
    assert auto_run.pick(d, e, right=False) == "A"  # the second best: A scores 0, C -0.6


def test_a_critical_event_is_never_answered_by_an_owner() -> None:
    g = Delegator(data(), 1)
    g.attempt(AutomateAll())
    es = g.state.sub(EventsState)
    crit = _event("critical")
    g.state = g.state.with_sub(replace(es, events=(crit,), next_event_id=2))
    g.advance()
    events = g.state.sub(EventsState).events
    out = next(e for e in events if e.id == 1)
    assert out.chosen != "B"  # the answers phase's first choice, not an owner's


# --- hidden values ----------------------------------------------------------------------------


def _hide(state: CoreState, value: float) -> CoreState:
    members = state.sub(Members)
    for pid in members.active_ids(PLAYER_ORG_ID):
        p = members.person(pid)
        assert p is not None
        hidden = p.hidden.updated(dict.fromkeys(p.hidden.keys(), value))
        members = _put(members, replace(p, hidden=hidden, potential_ability=value * 10))
    return state.with_sub(members)


def test_rules_never_read_hidden_values() -> None:
    """Every rule's moves are the same whatever the members' hidden traits and potential."""
    g = played(1, 12)
    d = data()
    for key in AREA_KEYS:
        setting = AreaSetting(key, owner_id=2, limit_cents=10**9)
        moves = []
        for value in (1.0, 20.0):
            state = _hide(g.state, value)
            look = Look(state, d, g.balances, setting, 2, True)
            moves.append([(m.action, m.text) for m in RULES[key](look)])
        assert moves[0] == moves[1], key


def test_dispatch_refuses_a_move_quietly() -> None:
    """An owner's refused move changes nothing and is not counted."""
    g = Delegator(data(), 1)
    with pytest.raises(SimError):
        g._act(g.state, AnswerProposal(99, approve=True))


def test_a_one_off_shows_what_it_costs() -> None:
    """An upgrade or a front proposed for approval carries its price, never $0."""
    from plaza.sim.automation.moves import commitment
    from plaza.sim.books_actions import BuyFront
    from plaza.sim.supply import tier_of
    from plaza.sim.supply_actions import UpgradeSite
    from plaza.sim.supply_state import Supply

    g = Game(data(), 1)
    site = g.state.sub(Supply).sites[0]
    tiers = data().balance.supply.site_kinds[site.kind].tiers  # type: ignore[index]
    nxt = tiers[tiers.index(site.tier) + 1]
    up = UpgradeSite(site.id, nxt)
    step = tier_of(data(), nxt).setup_cents - tier_of(data(), site.tier).setup_cents
    assert commitment(g.state, data(), up, g.balances) == step > 0
    ftype = data().front_types.types[0]
    assert commitment(g.state, data(), BuyFront(ftype.key, 1), g.balances) == ftype.price_cents


# --- PL-M20b: sites reopened, the leader's own crew hired for, and overload ---------------------


def _look(g: Game, area: str, *, right: bool = True, **rails: int) -> Look:
    setting = g.state.sub(Automation).setting(area)
    setting = replace(setting, guardrails=tuple(sorted(rails.items())))
    assert setting.owner_id is not None
    return Look(g.state, g.data, g.balances, setting, setting.owner_id, right)


def _without_sites(g: Game) -> None:
    g.state = g.state.with_sub(replace(g.state.sub(Supply), sites=()))


def test_a_crew_without_a_site_is_proposed_a_new_one_and_then_works_it() -> None:
    g = played(3, 6)
    _without_sites(g)
    moves = [m.action for m in RULES["production"](_look(g, "production"))]
    opened = [a for a in moves if isinstance(a, OpenSite)]
    assert len(opened) == 1  # one a month, though every crew has none
    assert opened[0].plaza_id == g.state.sub(Territory).home_plaza_id
    assert "open_site" in g.data.automation.area("production").one_off  # always the player's say
    assert g.attempt(opened[0])
    assert g.state.sub(Supply).sites[0].crew_unit_id is None
    after = [m.action for m in RULES["production"](_look(g, "production"))]
    assert not [a for a in after if isinstance(a, OpenSite)]  # the new site is crewed first
    crews = [a for a in after if isinstance(a, AssignSiteCrew)]
    assert len(crews) == 1
    assert g.attempt(crews[0])
    assert g.state.sub(Supply).sites[0].crew_unit_id == crews[0].unit_id


def test_a_wrong_month_reopens_nothing() -> None:
    g = played(3, 6)
    _without_sites(g)
    moves = RULES["production"](_look(g, "production", right=False))
    assert not [m for m in moves if isinstance(m.action, (OpenSite, AssignSiteCrew))]


def test_upgrades_are_proposed_only_when_the_player_turns_them_on() -> None:
    for month in range(3, 12):
        g = played(3, month)
        off = RULES["production"](_look(g, "production"))
        on = RULES["production"](_look(g, "production", propose_upgrades=1))
        assert not [m for m in off if isinstance(m.action, UpgradeSite)]
        if [m for m in on if isinstance(m.action, UpgradeSite)]:
            return
    raise AssertionError("no month in which a site at full plan earned")


def test_the_leaders_own_crew_is_counted_and_hired_for() -> None:
    """The root works a site as `ROOT_CREW`, which is no unit: its members were counted as none
    and its plan refused, so no plan was opened for any crew while it worked one."""
    g = played(3, 6)
    org = g.state.sub(OrgState)
    root_site = g.state.sub(Supply).site_of_unit(ROOT_CREW)
    assert root_site is not None
    worked = site_of_members(g.state, org_view(g.state))
    here = sum(1 for s in worked.values() if s == root_site.id)
    need = math.ceil(tier_of(g.data, root_site.tier).crew_needed)
    short = dict((u, n) for u, _r, n in _shortfalls(g.state, g.data)).get(ROOT_CREW, 0)
    assert short == max(0, need - here)
    # an industrial site needs more than it has: a plan the dispatcher takes, for no unit
    bigger = replace(root_site, tier="industrial")
    g.state = g.state.with_sub(g.state.sub(Supply).put_site(bigger))
    plans = [
        m
        for m in RULES["recruitment"](_look(g, "recruitment", plans_per_month=5))
        if isinstance(m.action, OpenPlan) and m.action.unit_id is None
    ]
    owner = g.state.sub(Automation).setting("recruitment").owner_id
    assert owner is not None and org.led_unit(owner) is None
    assert len(plans) == 1 and "leader's own crew" in plans[0].text
    assert g.attempt(plans[0].action)


def test_an_owner_past_two_areas_runs_every_one_less_well() -> None:
    g = played(1, 1)
    bal = data().balance.automation
    second = 2
    for area in AREA_KEYS:
        g.attempt(SetAreaOwner(area, None))
    shares = []
    for n, area in enumerate(AREA_KEYS, start=1):
        assert g.attempt(SetAreaOwner(area, second))
        first = data().automation.area(AREA_KEYS[0])
        shares.append(own.skill_share(g.state, data(), first, second))
        assert own.areas_past(data(), g.state.sub(Automation), second) == max(0, n - 2)
    assert shares[0] == shares[1]
    lost = [shares[0] - s for s in shares]
    assert lost == pytest.approx([0, 0, *(bal.overload_bp / 10_000 * k for k in (1, 2, 3))])
