"""ADR PL-0002 section 5: the twelve phases, one per sim-core slot, in Plaza's order. The
printed order is the guard; registration order cannot change it (SC-0005)."""

from __future__ import annotations

import itertools
import random

from simcore.turn import SLOTS, PhaseRegistry

from plaza.sim.turn import EXTRA_PHASES, PHASES, REGISTRY

EXPECTED = (
    "decisions.world_and_policy_shocks",
    "decisions.delegates",  # PL-M17: the area owners' month
    "decisions.answers",  # PL-M8: last month's open events resolve
    "decisions.harm_levels",  # PL-M7d: December, harm's part of the agency's levels
    "decisions.influence",  # PL-M16: resets, turn and expose, the month's relief
    "decisions.sitdowns",  # PL-M15: one left open ends, terms run out
    "actors.agency",
    "progress.rivals",
    "progress.conflict",  # PL-M7b
    "progress.imports",  # PL-M7c: producers paid before production buys its inputs
    "progress.research",  # PL-M11: projects paid before production (ADR PL-0014 section 7)
    "progress.corridors",  # PL-M14: the unentered regions' flows and alliance offers
    "operations.production",
    "revenue.logistics",
    "costs.markets_and_sales",
    "costs.market_quality",  # PL-M7d: reputation drift and the harm index
    "financing.laundering",
    "people.heat",
    "world.people",
    "world.territory",  # PL-M3a (Reece's decision 5; PL-0002 amended)
    "world.influence_costs",  # PL-M16: reach paid after plaza spending, then built
    "checks.council",
    "checks.leader",  # PL-M18: the leader's life, the family and a death's succession
    "checks.legitimacy",  # PL-M19: clean clocks, the trace, the review
    "report.events",
    "report.inventory",  # PL-M10c: product inventory at mean cost, after the events
    "requests.snapshot",
)


def test_the_order_is_pl_0002s() -> None:
    assert REGISTRY.describe() == EXPECTED
    assert tuple(slot for slot, _, _ in PHASES) == SLOTS


def test_registration_order_does_not_matter() -> None:
    orders = list(itertools.islice(itertools.permutations(PHASES), 50))
    shuffled = list(PHASES)
    random.Random(7).shuffle(shuffled)  # a test-only ordering, not a sim draw
    for order in [*orders, shuffled]:
        reg = PhaseRegistry()
        for slot, name, fn in order:
            reg.register(slot, name, fn)
        for slot, name, fn, after in reversed(EXTRA_PHASES):
            reg.register(slot, name, fn, after=after)
        assert reg.describe() == EXPECTED
