"""ADR PL-0009: Plaza's rows 20-40 on sim-core's table, `council` naming `governance`
(row 37 `strain` added at PL-M1a and row 38 `seat_act` at PL-M2; Reece, 2026-12-01; rows 39
`theft` and 40 `financier` at PL-M4; Reece, 2026-12-04; row 41 `producer` at PL-M7c)."""

from __future__ import annotations

import numpy as np
import pytest
from simcore.kernel.errors import StreamRegistrationError
from simcore.kernel.exact import ExactGenerator
from simcore.kernel.rng import CORE_RESERVED, CORE_STREAMS, RngFactory, StreamTable, derive

from plaza.sim.streams import ALIASES, OWN_ROWS, TABLE, rng_factory

PL_0009 = {
    "market": 20,
    "production": 21,
    "shipment": 22,
    "plaza": 23,
    "heat": 24,
    "agency": 25,
    "case": 26,
    "informant": 27,
    "laundering": 28,
    "rival_org": 29,
    "war": 30,
    "supplier": 31,
    "council_vote": 32,
    "recruit_pool": 33,
    "org_gen": 34,
    "price": 35,
    "policy": 36,
    "strain": 37,
    "seat_act": 38,
    "theft": 39,
    "financier": 40,
    "producer": 41,  # PL-M7c (brief question 6)
    "automation": 42,  # PL-M17 (ADR PL-0017 section 4)
    "rival_research": 43,  # PL-M11 (ADR PL-0014, stream row 43)
    "influence": 44,  # PL-M16 (ADR PL-0016; 43 is PL-M11's)
    "precursor": 45,  # PL-M12 (ADR PL-0022)
    "corridor": 47,  # PL-M14 (ADR PL-0015; 46 left to PL-M19)
    "asset_trace": 60,  # PL-M19 (ADR PL-0018)
    "sitdown": 61,  # PL-M15 (ADR PL-0023)
    "leader_life": 50,  # PL-M18 (ADR PL-0021 section 2; 43-49 left to the other lanes)
    "family": 51,  # PL-M18
}


def test_own_rows_are_pl_0009s_table() -> None:
    assert dict(OWN_ROWS) == PL_0009
    # PL-M11 43, PL-M16 44, PL-M12 45, PL-M14 47, PL-M19 60, PL-M15 61
    assert sorted(OWN_ROWS.values()) == [*range(20, 46), 47, 50, 51, 60, 61]
    assert not set(OWN_ROWS.values()) & set(CORE_RESERVED)


def test_table_holds_the_core_rows_unchanged_and_the_alias() -> None:
    for name, sid in CORE_STREAMS.items():
        assert TABLE.id_of(name) == sid
    assert dict(ALIASES) == {"council": "governance", "desertion": "resign"}
    assert TABLE.id_of("council") == CORE_STREAMS["governance"] == 17
    assert TABLE.id_of("desertion") == CORE_STREAMS["resign"] == 11  # PL-0009: resign -> desertion
    assert len(TABLE.ids) == len(CORE_STREAMS) + len(PL_0009) + len(ALIASES)


def test_registration_refuses_the_reserved_and_core_ranges() -> None:
    with pytest.raises(StreamRegistrationError):
        StreamTable.build({"later": 200})
    with pytest.raises(StreamRegistrationError):
        StreamTable.build({"hiring_again": 2})


def test_draws_are_seeded_derived_and_independent() -> None:
    a, b = rng_factory(42), rng_factory(42)
    assert isinstance(a, RngFactory) and a.table is TABLE
    first = a.stream(5, "plaza", 3).integers(0, 1_000_000, 8)
    assert np.array_equal(first, b.stream(5, "plaza", 3).integers(0, 1_000_000, 8))
    assert np.array_equal(first, derive(42, 5, 23, 3, exact=True).integers(0, 1_000_000, 8))
    assert not np.array_equal(first, a.stream(5, "plaza", 4).integers(0, 1_000_000, 8))
    assert not np.array_equal(
        first, rng_factory(43).stream(5, "plaza", 3).integers(0, 1_000_000, 8)
    )


def test_the_factory_draws_platform_exact() -> None:
    """PL-M9b (SC-0020): every stream is an ExactGenerator on the unchanged derivation."""
    rng = rng_factory(42)
    assert rng.exact and rng.generator_type is ExactGenerator
    for name in (*OWN_ROWS, *ALIASES, "hiring", "morale", "actions", "delegate"):
        assert type(rng.stream(5, name, 1)) is ExactGenerator, name
    # Same words as numpy's own generator on the same stream: integers and random never call
    # the C library, so they match numpy's draws to the bit.
    plain = derive(42, 5, 23, 3)
    exact = rng.stream(5, "plaza", 3)
    assert np.array_equal(plain.integers(0, 1_000_000, 8), exact.integers(0, 1_000_000, 8))
    assert plain.random() == exact.random()


def test_exact_draws_repeat_for_a_seed() -> None:
    """Seeded: the draws Plaza makes (normal, random, integers) are identical on two factories
    built from one seed, and differ for another seed."""

    def draws(seed: int) -> list[float]:
        out: list[float] = []
        for turn in range(24):
            gen = rng_factory(seed).stream(turn, "production", 7)
            out += [float(gen.normal(0.0, 250.0)), float(gen.random()), float(gen.integers(9))]
        return out

    assert draws(1) == draws(1)
    assert draws(1) != draws(2)
