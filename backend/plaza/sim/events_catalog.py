"""Plaza's event vocabulary on sim-core's events framework (PL-M8 sub-task 1; SC-0014).

The catalog names what Plaza's events are made of: five categories, the triggers its engine
computes each month (`plaza.sim.events_world`), three crises that pause the turn, the
engine-queued triggers (a raid and each storyline's ending), the effects a choice may carry
(each applied through an `EffectRegistry`, `plaza.sim.events_effects`), and the placeholders
a template may write. The target words are Plaza's: the **organisation** (the entity), a
**rival** (the party slot) and a **plaza** (the project slot); person, pair and unit (a cell)
keep sim-core's words. Sites, routes, fronts and cases are named in words (the `item`
placeholder, from the subject's `area`), never targeted: their effects land on their plaza,
the organisation or the people concerned (brief question 6).

sim-core asks every category to have a minor, a major and a critical template, so Plaza groups
its systems into five categories (Decisions made): members; operations (territory, supply,
shipments, books); enforcement (heat and the agency); the council; rivals. PL-M8b adds a sixth,
conflict (PL-M7b's wars and alliances; brief question 2), with its own critical event: a war
on a plaza the organisation holds. A war's events name it in words (`item`, from the subject's
`area` `war:<id>`); their choices may call PL-M7b's own war actions through four valueless,
template-only effects (accept or decline a truce, raise the war's intensity a step, scale it
back to pressure).
"""

from __future__ import annotations

from typing import ClassVar, Final

from simcore.events.catalog import EffectKind, EventCatalog, TargetScheme
from simcore.events.templates import EventTemplate

STREAM: Final = "events"  # core row 6, key (turn,): the director's month

ORGANISATION: Final = "organisation"
RIVAL: Final = "rival"
PLAZA: Final = "plaza"

CATEGORIES: Final = ("members", "operations", "enforcement", "council", "rivals", "conflict")

# Computed triggers, in the order `PlazaWorld.trigger_hits` returns them.
TRIGGERS: Final = (
    "desertion_talk",
    "rising_star",
    "suspected_informant",
    "plaza_contest",
    "loyal_plaza",
    "supply_shortage",
    "named_result",
    "named_loss",
    "front_audit",
    "cash_theft",
    "heat_warning",
    "case_stage",
    "challenger",
    "poaching_offer",
    "rival_tip_off",
    "rival_rise",
    "war_opened",  # PL-M8b: a rival's war on a plaza the organisation claims
    "war_plaza_won",
    "war_plaza_lost",
    "truce_offered",
    "war_exhaustion",
    "alliance_formed",
    "alliance_betrayed",
    "colleague_clash",  # PL-M10c: a working pair at strained or below
    "colleague_bond",  # PL-M10c: a working pair at good or above
    "quiet_month",
)
# The four critical events (Reece's decision on question 2); the fourth, a war, from PL-M8b.
CRISES: Final = ("leader_captured", "crew_split", "removal_vote", "war_on_held_plaza")
# Queued by the engine by template id, never drawn: a raid, and each storyline's ending.
ENGINE_QUEUED: Final = (
    "site_raided",
    "investigation_end",
    "informant_end",
    "succession_end",
    "rival_end",
)

# Effect names.
MORALE: Final = "morale"
HEAT: Final = "heat"
PRESS: Final = "press"
CONTROL: Final = "plaza_control"
LOYALTY: Final = "plaza_loyalty"
CONFIDENCE: Final = "confidence"
RELATION: Final = "relation"
COLLEAGUES: Final = "colleagues"  # PL-M10c: a pair's relationship, in points (-100..100)
CASH: Final = "cash"
MEMBER_LEAVES: Final = "member_leaves"
ACCEPT_TRUCE: Final = "accept_truce"  # PL-M8b: PL-M7b's answer_truce, accepting
DECLINE_TRUCE: Final = "decline_truce"  # answer_truce, declining
ESCALATE_WAR: Final = "escalate_war"  # set_war_intensity one step up
CALM_WAR: Final = "calm_war"  # set_war_intensity to pressure and set_war_spending to 0
WAR_EFFECTS: Final = (ACCEPT_TRUCE, DECLINE_TRUCE, ESCALATE_WAR, CALM_WAR)

PEOPLE: Final = ("person", "other", "pair", "unit", ORGANISATION)
EFFECTS: Final = (
    EffectKind(MORALE, PEOPLE),
    EffectKind(HEAT, ("person", "other", ORGANISATION)),
    EffectKind(PRESS, (ORGANISATION,)),
    EffectKind(CONTROL, (PLAZA,)),
    EffectKind(LOYALTY, (PLAZA,)),
    EffectKind(CONFIDENCE, ("person", ORGANISATION)),
    EffectKind(RELATION, (RIVAL,)),
    EffectKind(COLLEAGUES, ("pair",)),  # PL-M10c
    EffectKind(CASH, (ORGANISATION,), money=True),
    EffectKind(
        MEMBER_LEAVES, ("person", "other"), valueless=True, not_minor=True, template_only=True
    ),
    EffectKind("follow_up", ("",), valueless=True),
    EffectKind(ACCEPT_TRUCE, (ORGANISATION,), valueless=True, not_minor=True, template_only=True),
    EffectKind(DECLINE_TRUCE, (ORGANISATION,), valueless=True, not_minor=True, template_only=True),
    EffectKind(ESCALATE_WAR, (ORGANISATION,), valueless=True, not_minor=True, template_only=True),
    EffectKind(CALM_WAR, (ORGANISATION,), valueless=True, template_only=True),
)

# What a template may write in braces. `amount` is a sum (the subject's, else the template's
# first money effect); `item` is the subject's thing in words (a site, route, front, case or
# product, from its `area`); `months` a number of months.
PLACEHOLDERS: Final = (
    "person",
    "other",
    "unit",
    PLAZA,
    RIVAL,
    "item",
    "amount",
    "months",
    ORGANISATION,
    "relationship",  # PL-M10c: a pair's label (hostile, strained, neutral, good, close)
)

_P: Final = frozenset({"person", "unit", "pair"})
SUPPLIES: Final = {
    "desertion_talk": _P,
    "rising_star": _P,
    "suspected_informant": _P,
    "plaza_contest": frozenset({PLAZA}),
    "loyal_plaza": frozenset({PLAZA}),
    "supply_shortage": frozenset({"item"}),
    "named_result": frozenset({"item"}),
    "named_loss": frozenset({"item"}),
    "front_audit": frozenset({"item"}),
    "cash_theft": frozenset(),
    "heat_warning": frozenset({"item"}),
    "case_stage": frozenset({"item"}),
    "challenger": frozenset({"person", "unit", PLAZA}),
    "poaching_offer": frozenset({RIVAL}),
    "rival_tip_off": frozenset({RIVAL}),
    "rival_rise": frozenset({RIVAL}),
    "quiet_month": frozenset(),
    "leader_captured": frozenset({"person"}),
    "crew_split": frozenset({"person", "unit", PLAZA}),
    "removal_vote": frozenset({"person", "unit", PLAZA}),
    "site_raided": frozenset({"item", PLAZA}),
    "investigation_end": frozenset({"item"}),
    "informant_end": frozenset({"person", "unit"}),
    "succession_end": frozenset({"person"}),
    "rival_end": frozenset({RIVAL}),
    "war_opened": frozenset({RIVAL, PLAZA, "item"}),
    "war_plaza_won": frozenset({RIVAL, PLAZA, "item"}),
    "war_plaza_lost": frozenset({RIVAL, PLAZA, "item"}),
    "truce_offered": frozenset({"item"}),
    "war_exhaustion": frozenset({RIVAL, "item"}),
    "alliance_formed": frozenset({RIVAL}),
    "alliance_betrayed": frozenset({RIVAL}),
    "war_on_held_plaza": frozenset({RIVAL, PLAZA, "item"}),
    "colleague_clash": frozenset({"person", "other", "pair", "relationship"}),  # PL-M10c
    "colleague_bond": frozenset({"person", "other", "pair", "relationship"}),
}

CATALOG: Final = EventCatalog(
    categories=CATEGORIES,
    triggers=TRIGGERS,
    effects=EFFECTS,
    placeholders=PLACEHOLDERS,
    crises=CRISES,
    engine_queued=ENGINE_QUEUED,
    quiet="quiet_month",
    supplies=SUPPLIES,
    always=frozenset({ORGANISATION, "amount", "months"}),
)

SCHEME: Final = TargetScheme(entity=ORGANISATION, party=RIVAL, project=PLAZA)


class PlazaTemplate(EventTemplate):
    """A Plaza event template, checked against Plaza's catalog at load."""

    catalog: ClassVar[EventCatalog | None] = CATALOG
