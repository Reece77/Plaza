"""The keys research modifies (PL-M11; ADR PL-0014 section 2): a closed list, each naming the one
place the engine reads it. A modifier is signed basis points on the key's value; with nothing
researched the factor is exactly 1 and the read site skips it, so v1's arithmetic is untouched.

| key | read site | what it scales |
| --- | --- | --- |
| `site.output` | `supply.production_month` | a site's lots made |
| `site.quality_ceiling` | `supply.quality_ceiling_bp` | a site's quality ceiling (at most 10,000) |
| `supply.cost` | `supply.unit_cost_cents` | the price of each supply unit |
| `route.haul_cost` | `logistics.haul_cost_cents` | a lot's haul cost per hop |
| `route.theft` | `logistics.outcome_rates` | a named shipment's theft rate |
| `route.delay` | `logistics.outcome_rates` | a named shipment's delay rate |
| `route.capacity` | `logistics.capacity_lots` | a route's lots a month |
| `route.seizure` | `seizure_odds.seizure_rates` | a route's seized and partly seized rates |
| `site.heat` | `heat.site_sources` | heat a site adds |
| `case.odds` | `cases.odds_terms` | a case's stage odds against the organisation |
| `front.fee` | `fronts.fee_bp` | a front's laundering fee |
| `front.exposure_gain` | `fronts.exposure_gain` | a front's exposure gained above plausible |
| `books.theft` | `fronts.theft_month` | the chance dirty cash held in quantity is stolen |
| `financier.rate` | `financiers.instalment` | a loan's monthly interest |
| `informant.recruit` | `informants.approach_bp` | the agency's chance of approaching a member |
| `suspicion.width` | `informants.suspicion_width` | the width of a shown suspicion range |
| `plaza.patronage_cost` | `territory` patronage | what patronage in a plaza costs |
| `desertion` | `recruitment.PlazaRecruiting.resign` | a member's monthly desertion chance |
| `org.coordination` | `structure.overhead_bp` | each member's coordination overhead |
| `recruit.pool` | `recruitment.PlazaRecruiting.channel_terms` | recruits a pool brings a month |
"""

from __future__ import annotations

from typing import Final

KEYS: Final = frozenset(
    {
        "site.output",
        "site.quality_ceiling",
        "supply.cost",
        "route.haul_cost",
        "route.theft",
        "route.delay",
        "route.capacity",
        "route.seizure",
        "site.heat",
        "case.odds",
        "front.fee",
        "front.exposure_gain",
        "books.theft",
        "financier.rate",
        "informant.recruit",
        "suspicion.width",
        "plaza.patronage_cost",
        "desertion",
        "org.coordination",
        "recruit.pool",
    }
)

# A rival is a set of aggregates (PL-M7a): research reaches it through these four of its own
# keys, read in `plaza.sim.rivals._month`. A node with no `rival_key` is never a rival's.
RIVAL_KEYS: Final = frozenset({"capacity", "costs", "heat", "attrition"})

# The agency capabilities a concealment node may be rated against (agencies.yaml, PL-M5b).
CAPABILITIES: Final = frozenset(
    {"surveillance", "informant_programmes", "financial_intelligence", "interdiction"}
)
