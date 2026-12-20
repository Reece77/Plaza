"""The keys research modifies (PL-M11; ADR PL-0014 section 2): a closed list, each naming the one
place the engine reads it. A modifier is signed basis points on the key's value; with nothing
researched the factor is exactly 1 and the read site skips it, so v1's arithmetic is untouched.

| key | read site | what it scales |
| --- | --- | --- |
| `site.output` | `supply.production_month` | a site's lots made |
| `site.quality_ceiling` | `supply.quality_ceiling_bp` | a site's quality ceiling (at most 10,000) |
| `supply.cost` | `supply.unit_cost_cents` | the price of each supply unit |
| `route.haul_cost` | `logistics.route_terms` | a lot's haul cost per hop |
| `route.theft` | `logistics.outcome_bands` | a named shipment's theft rate |
| `route.delay` | `logistics.outcome_bands` | a named shipment's delay rate |
| `route.capacity` | `logistics.capacity_lots` | a route's lots a month |
| `route.seizure` | `seizure_odds.seizure_rates` | a route's seized and partly seized rates |
| `site.heat` | `heat.site_sources` | heat a site adds |
| `case.odds` | `cases.odds_terms` | a case's stage odds against the organisation |
| `front.fee` | `fronts.fee_bp` | a front's laundering fee |
| `front.exposure_gain` | `fronts.exposure_delta_bp` | a front's exposure gained above plausible |
| `books.theft` | `fronts.theft_chance_bp` | the chance dirty cash held in quantity is stolen |
| `financier.rate` | `financiers.rate_bp_of` | a loan's monthly interest |
| `informant.recruit` | `informants.approach_bp` | the agency's chance of approaching a member |
| `suspicion.line` | `informants.suspicion_width` | the seat effect narrow readings need |
| `plaza.patronage_cost` | `territory.gate_spending` | what patronage in a plaza costs |
| `desertion` | `recruitment.PlazaRecruiting.resign_factor` | a member's monthly desertion chance |
| `org.coordination` | `structure.overhead_bp` | each member's coordination overhead |
| `recruit.appeal` | `recruitment.PlazaRecruiting.pitch_bonus` | an offer's appeal, as pay |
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
        "suspicion.line",
        "plaza.patronage_cost",
        "desertion",
        "org.coordination",
        "recruit.appeal",
    }
)

# A rival is a set of aggregates (PL-M7a): research reaches it through these four of its own
# keys, read in `plaza.sim.rivals._month`. A node with no `rival_key` is never a rival's.
RIVAL_KEYS: Final = frozenset({"capacity", "costs", "heat", "attrition"})

# The agency capabilities a concealment node may be rated against (agencies.yaml, PL-M5b).
CAPABILITIES: Final = frozenset(
    {"surveillance", "informant_programmes", "financial_intelligence", "interdiction"}
)

# Each key's label on the Research screen and in Explain.
LABELS: Final[dict[str, str]] = {
    "site.output": "Site output",
    "site.quality_ceiling": "Quality ceiling",
    "supply.cost": "Supply cost",
    "route.haul_cost": "Haul cost",
    "route.theft": "Shipment theft",
    "route.delay": "Shipment delay",
    "route.capacity": "Route capacity",
    "route.seizure": "Seizure odds",
    "site.heat": "Site heat",
    "case.odds": "Case odds",
    "front.fee": "Laundering fee",
    "front.exposure_gain": "Front exposure gained",
    "books.theft": "Cash theft",
    "financier.rate": "Loan rate",
    "informant.recruit": "Approaches to members",
    "suspicion.line": "Security effect for narrow readings",
    "plaza.patronage_cost": "Patronage cost",
    "desertion": "Desertion",
    "org.coordination": "Coordination overhead",
    "recruit.appeal": "Offer appeal",
}
