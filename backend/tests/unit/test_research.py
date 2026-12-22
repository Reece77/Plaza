"""PL-M11: the research tree (ADR PL-0014; brief sub-tasks 2-7).

The tree's data, the factor every read site applies, the player's actions and the month's
payments and progress, researchers, decay, the P2P era's early node, and rivals' research."""

from __future__ import annotations

from dataclasses import replace

import pytest
from simcore.kernel.ledger import account_balance
from simcore.state import CoreState

from plaza.sim.actions import ACTION_KINDS
from plaza.sim.agency_state import AgencyState, CapabilityState
from plaza.sim.books import DIRTY_CASH
from plaza.sim.data_models import GameData
from plaza.sim.errors import ResearchRuleError
from plaza.sim.members import Members
from plaza.sim.research.actions import (
    RESEARCH_KINDS,
    AssignResearcher,
    StartResearch,
    StopResearch,
)
from plaza.sim.research.keys import CAPABILITIES, KEYS, RIVAL_KEYS
from plaza.sim.research.modifiers import (
    decay_share_bp,
    factor_bp,
    player_factor_bp,
    research_parts,
    scale,
    scale_float,
)
from plaza.sim.research.projects import (
    RESEARCH_ACCOUNT,
    can_start,
    family_open,
    known_now,
    now_ym,
    speed_bp,
)
from plaza.sim.research.rivals import choose, rival_factor_bp
from plaza.sim.research.state import BP, Known, Project, Research
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.structure import player_person
from tests.support import Game, rival_research_ungated

# --- the tree's data ---------------------------------------------------------------------


def test_the_tree_has_six_branches_and_its_founding_nodes(data: GameData) -> None:
    tree = data.research
    assert [b.key for b in tree.branches] == [
        "production",
        "logistics",
        "concealment",
        "finance",
        "security",
        "organisation",
    ]
    founding = [n for n in tree.nodes if n.founding is not None]
    assert {n.founding.family for n in founding if n.founding and n.founding.family} == {
        f.key for f in data.process_families.families
    }
    assert {n.founding.tier for n in founding if n.founding and n.founding.tier} == {
        t.key for t in data.equipment_tiers.tiers
    }
    # only the P2P era (default 1) and PL-M12's substitution families can be researched early
    eras = [f"family_{f.family}" for f in data.precursor_eras.families]
    early = [n.key for n in founding if n.researchable]
    assert early[0] == "family_p2p_era" and sorted(early[1:]) == sorted(eras)
    assert len(tree.nodes) == len({n.id for n in tree.nodes}) == len({n.key for n in tree.nodes})


def test_every_modifier_reads_a_listed_key_with_a_cap(data: GameData) -> None:
    caps = data.balance.research.caps_bp
    assert set(caps) == KEYS
    for node in data.research.nodes:
        for m in node.modifiers:
            assert m.key in KEYS, (node.key, m.key)
        if node.rival_key is not None:
            assert node.rival_key in RIVAL_KEYS
        if node.decay is not None:
            assert node.decay.capability in CAPABILITIES
            assert node.branch == "concealment"


def test_research_actions_are_registered() -> None:
    assert set(RESEARCH_KINDS) <= set(ACTION_KINDS)


# --- the factor ----------------------------------------------------------------------------


def test_with_nothing_known_every_factor_is_one(data: GameData) -> None:
    g = Game(data)
    for key in KEYS:
        assert player_factor_bp(g.state, data, key) == BP
        assert factor_bp(g.state, data, PLAYER_ORG_ID, key) == BP
        assert research_parts(g.state, data, key) == ()
    assert scale(12_345, BP) == 12_345
    assert scale_float(0.1, BP) == 0.1


def _knowing(state: CoreState, *keys: str, turn: int = -1) -> CoreState:
    research = state.sub(Research)
    for key in keys:
        research = research.with_known(Known(PLAYER_ORG_ID, key, turn))
    return state.with_sub(research)


def test_a_known_node_counts_from_the_month_after_it_completed(data: GameData) -> None:
    g = Game(data)
    now = _knowing(g.state, "routing_1", turn=g.state.turn)
    assert player_factor_bp(now, data, "route.haul_cost") == BP
    before = _knowing(g.state, "routing_1", turn=g.state.turn - 1)
    assert player_factor_bp(before, data, "route.haul_cost") == BP - 500


def test_a_line_adds_and_the_cap_bounds_it(data: GameData) -> None:
    g = Game(data)
    state = _knowing(g.state, "routing_1", "routing_2", "routing_3")
    cap = data.balance.research.caps_bp["route.haul_cost"]
    assert player_factor_bp(state, data, "route.haul_cost") == BP - min(cap, 3000)
    assert [bp for _l, bp in research_parts(state, data, "route.haul_cost")] == [
        -500,
        -1000,
        -1500,
    ]


def _at_level(state: CoreState, capability: str, level: int) -> CoreState:
    ag = state.sub(AgencyState)
    caps = [c for c in ag.capabilities if c.key != capability]
    caps.append(CapabilityState(capability, level))
    return state.with_sub(replace(ag, capabilities=tuple(sorted(caps, key=lambda c: c.key))))


def test_concealment_decays_as_the_agency_rises_past_its_rating(data: GameData) -> None:
    g = Game(data)
    node = data.research.by_key("concealment_1")
    assert node is not None and node.decay is not None
    rated = node.decay.rated_level
    step = data.balance.research.decay_bp
    state = _knowing(g.state, "concealment_1")
    for above in range(0, 6):
        s = _at_level(state, node.decay.capability, rated + above)
        share = decay_share_bp(s, data, node)
        assert share == max(0, BP - step * above)
        assert player_factor_bp(s, data, "route.seizure") == BP - (500 * share // BP)
    # a node that does not decay keeps its effect at any level
    other = data.research.by_key("routing_1")
    assert other is not None
    assert decay_share_bp(_at_level(state, "interdiction", 5), data, other) == BP


# --- actions ---------------------------------------------------------------------------------


def test_a_founding_node_cannot_be_researched(data: GameData) -> None:
    g = Game(data)
    with pytest.raises(ResearchRuleError, match="cannot be researched"):
        g.act(StartResearch("tier_small_lab"))


def test_prerequisites_and_one_project_per_branch(data: GameData) -> None:
    g = Game(data)
    with pytest.raises(ResearchRuleError, match="first"):
        g.act(StartResearch("routing_2"))
    g.act(StartResearch("routing_1"))
    with pytest.raises(ResearchRuleError, match="running in this branch"):
        g.act(StartResearch("reliable_crews_1"))
    g.act(StartResearch("clean_channels_1"))  # another branch runs alongside
    assert len(g.state.sub(Research).projects) == 2


def test_the_leader_cannot_research(data: GameData) -> None:
    g = Game(data)
    leader = player_person(g.state)
    assert leader is not None
    with pytest.raises(ResearchRuleError, match="leader"):
        g.act(StartResearch("routing_1", leader))


def _member(state: CoreState) -> int:
    leader = player_person(state)
    return next(p for p in state.sub(Members).active_ids(PLAYER_ORG_ID) if p != leader)


def test_a_researcher_counts_toward_no_crew(data: GameData) -> None:
    g = Game(data)
    pid = _member(g.state)
    g.act(StartResearch("routing_1", pid))
    assert pid in g.state.sub(Research).researchers()
    g.act(AssignResearcher("logistics", None))
    assert pid not in g.state.sub(Research).researchers()


def _with_skill(state: CoreState, pid: int, skill: str, value: float, style: str) -> CoreState:
    members = state.sub(Members)
    person = members.person(pid)
    assert person is not None
    p = replace(person, skills=person.skills.updated({skill: value}), work_style=style)
    people = tuple(p if q.id == pid else q for q in members.people)
    return state.with_sub(replace(members, people=people))


def test_a_skilled_researcher_works_faster_up_to_the_cap(data: GameData) -> None:
    g = Game(data)
    pid = _member(g.state)
    rb = data.balance.research
    project = Project(PLAYER_ORG_ID, "routing_1", "logistics", 0, researcher_id=pid)
    skill = data.research.branch("logistics").skill
    for value in (1.0, rb.ref_skill):
        assert speed_bp(_with_skill(g.state, pid, skill, value, "steady"), data, project) == BP
    above = rb.ref_skill + 4.0
    want = min(rb.max_speed_bp, BP + int(rb.skill_step_bp * 4.0))
    assert speed_bp(_with_skill(g.state, pid, skill, above, "steady"), data, project) == want
    styled = _with_skill(g.state, pid, skill, above, "researcher")
    assert speed_bp(styled, data, project) == min(rb.max_speed_bp, want + rb.style_bp)
    top = _with_skill(g.state, pid, skill, 20.0, "researcher")
    best = BP + int(rb.skill_step_bp * (20.0 - rb.ref_skill)) + rb.style_bp
    assert speed_bp(top, data, project) == min(rb.max_speed_bp, best) <= rb.max_speed_bp
    assert speed_bp(g.state, data, replace(project, researcher_id=None)) == BP


# --- the month -------------------------------------------------------------------------------


def _dirty(g: Game) -> int:
    return account_balance(g.balances, PLAYER_ORG_ID, DIRTY_CASH)


def test_a_project_pays_by_instalments_and_completes(data: GameData) -> None:
    g = Game(data)
    node = data.research.by_key("routing_1")
    assert node is not None
    cost, months = node.project_cost()
    g.act(StartResearch("routing_1"))
    paid = 0
    for _ in range(months):
        assert _dirty(g) >= cost  # the stake covers a first node
        g.advance()
        paid = account_balance(g.balances, PLAYER_ORG_ID, RESEARCH_ACCOUNT)
    assert paid == cost
    research = g.state.sub(Research)
    assert research.projects == ()
    done = research.known_of(PLAYER_ORG_ID)
    assert [(k.node, k.turn) for k in done] == [("routing_1", g.state.turn - 1)]
    # it counts from the month after the one it completed in, not within that month
    assert not known_now(replace(g.state, turn=g.state.turn - 1), data, PLAYER_ORG_ID, node)
    assert known_now(g.state, data, PLAYER_ORG_ID, node)
    assert any(i.kind == "research_done" for r in g.results for i in r.log_items)


def test_stopping_keeps_progress_and_resuming_continues(data: GameData) -> None:
    g = Game(data)
    g.act(StartResearch("routing_1"))
    g.advance(2)
    kept = g.state.sub(Research).project(PLAYER_ORG_ID, "routing_1")
    assert kept is not None and kept.progress_bp == 2 * BP
    g.act(StopResearch("logistics"))
    g.advance()
    stopped = g.state.sub(Research).project(PLAYER_ORG_ID, "routing_1")
    assert stopped is not None and not stopped.active
    assert (stopped.progress_bp, stopped.paid_cents) == (kept.progress_bp, kept.paid_cents)
    g.act(StartResearch("routing_1"))
    resumed = g.state.sub(Research).project(PLAYER_ORG_ID, "routing_1")
    assert resumed is not None and resumed.active and resumed.progress_bp == 2 * BP


def test_an_unpaid_month_makes_no_progress_and_is_recorded(data: GameData) -> None:
    from plaza.sim.books_state import Books

    g = Game(data)
    g.act(StartResearch("lender_terms_1"))
    # the month starts deep in debt at home (the test's balances, not a posting), so the
    # month's income before the research phase cannot cover the instalment
    g.balances = {
        k: (-(10**12) if k[0] == PLAYER_ORG_ID and k[1] == DIRTY_CASH else v)
        for k, v in g.balances.items()
    }
    g.advance()
    project = g.state.sub(Research).project(PLAYER_ORG_ID, "lender_terms_1")
    assert project is not None and project.progress_bp == 0 and project.paid_cents == 0
    assert any(u.kind == "research" for u in g.state.sub(Books).unpaid)


# --- founding: the P2P era early ----------------------------------------------------------


def test_the_p2p_era_opens_early_only_once_researched(data: GameData) -> None:
    g = Game(data)
    node = data.research.by_key("family_p2p_era")
    assert node is not None and node.early is not None and node.founding is not None
    family = node.founding.family
    assert family is not None
    assert not family_open(g.state, data, family)
    assert not can_start(g.state, data, PLAYER_ORG_ID, node).ok  # before its early date
    while now_ym(g.state) < node.early.available_from:
        g.advance()
    assert can_start(g.state, data, PLAYER_ORG_ID, node).ok
    state = _knowing(g.state, "family_p2p_era", turn=g.state.turn - 1)
    assert family_open(state, data, family)


# --- rivals ----------------------------------------------------------------------------------


def test_a_rivals_choice_is_seeded(data: GameData) -> None:
    g = Game(data)
    g.advance(11)  # December 2006: rivals exist
    from plaza.sim.rivals_state import Rivals

    rival = g.state.sub(Rivals).active()[0]
    rich = 10**12
    a = choose(g.state, rng_factory(7), data, rival, rich, 1)
    b = choose(g.state, rng_factory(7), data, rival, rich, 1)
    assert a is not None and a == b
    assert a.rival_key is not None
    assert choose(g.state, rng_factory(7), data, rival, 0, 1) is None  # too poor


def test_rivals_research_from_their_first_december(data: GameData) -> None:
    """Question 3: rivals may research from 2006. Only their cash holds them back
    (`rival_cash_months`): without the gate, rivals start in December 2006."""
    g = Game(rival_research_ungated(data))
    g.advance(12)
    research = g.state.sub(Research)
    assert research.rival_projects, "no rival started a project in December 2006"
    assert {p.started_turn for p in research.rival_projects} == {11}
    rid = research.rival_projects[0].org_id
    assert rival_factor_bp(g.state, data, rid, "capacity") == BP  # nothing known yet


def test_with_research_untaken_each_family_opens_on_its_v1_date(data: GameData) -> None:
    g = Game(data)
    eras = {f.family for f in data.precursor_eras.families}  # PL-M12: test_precursor_eras.py
    for fam in data.process_families.families:
        if fam.key in eras:
            continue
        assert fam.available_from is not None
        turn = (fam.available_from[0] - 2006) * 12 + fam.available_from[1] - 1
        for t, want in ((turn - 1, False), (turn, True)):
            if t < 0:
                continue
            state = replace(g.state, turn=t)
            assert family_open(state, data, fam.key) is want, (fam.key, t)


def test_explain_breakdowns_gain_a_research_line(data: GameData) -> None:
    from plaza.sim.logistics_views import explain_capacity, explain_cost

    g = Game(data)
    assert not any("Research" in x.label for x in explain_cost(g.state, data, 1).notes)
    state = _knowing(g.state, "routing_1", "throughput_1")
    cost = explain_cost(state, data, 1)
    assert any(x.label.startswith("Research: Routing I") for x in cost.notes)
    cap = explain_capacity(state, data, 1)
    assert ("Research: Throughput I", 1000) in [(x.label, x.value) for x in cap.lines]
