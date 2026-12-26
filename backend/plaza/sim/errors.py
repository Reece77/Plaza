"""Plaza's domain errors. Each subclasses a `simcore.kernel.errors` error and keeps a stable
`code` the API maps to an HTTP status."""

from __future__ import annotations

from simcore.kernel.errors import InvalidDataError, NotFoundError, SimError


class SaveNotFoundError(NotFoundError):
    code = "save_not_found"


class SaveExistsError(SimError):
    code = "save_exists"


class InvalidSaveNameError(SimError):
    code = "invalid_save_name"


class GameOverError(SimError):
    """The campaign has ended; no further turn can be played."""

    code = "game_over"


class UnknownScenarioError(InvalidDataError):
    code = "unknown_scenario"


class UnknownDifficultyError(InvalidDataError):
    code = "unknown_difficulty"


class UnknownBackgroundError(InvalidDataError):
    code = "unknown_background"


class UnknownKpiError(NotFoundError):
    code = "unknown_kpi"


class InvalidLeaderAgeError(SimError):
    """The leader's age at New game is outside `members.leader_age_range` (spec 2.1)."""

    code = "invalid_leader_age"


class PersonNotFoundError(NotFoundError):
    code = "person_not_found"


class PlazaNotFoundError(NotFoundError):
    """No plaza with that id on the map (PL-M3a)."""

    code = "plaza_not_found"


class TerritoryRuleError(SimError):
    """A territory action breaks a rule: a claim with no held neighbour, releasing the home
    plaza, a region assigned to one plaza (PL-M3a)."""

    code = "territory_rule"


class SiteNotFoundError(NotFoundError):
    """No site with that id (PL-M3b)."""

    code = "site_not_found"


class SupplyRuleError(SimError):
    """A site or sales action breaks a rule: a site outside a held plaza, a kind that cannot
    make the product, a family not yet open, a supplier for the wrong input, too little cash
    (PL-M3b)."""

    code = "supply_rule"


class FrontNotFoundError(NotFoundError):
    """No front with that id (PL-M4)."""

    code = "front_not_found"


class FinancierNotFoundError(NotFoundError):
    """No financier with that id (PL-M4)."""

    code = "financier_not_found"


class LoanNotFoundError(NotFoundError):
    """No open loan with that id (PL-M4)."""

    code = "loan_not_found"


class BooksRuleError(SimError):
    """A books action breaks a rule: a front outside a held plaza or its type's zones, too
    little cash, an amount above a ceiling or what is owed, a financier who will not lend
    (PL-M4)."""

    code = "books_rule"


class RouteNotFoundError(NotFoundError):
    """No route with that id in the catalogue, or not open (PL-M3c)."""

    code = "route_not_found"


class LogisticsRuleError(SimError):
    """A route action breaks a rule: closing a route with cargo or cash in transit, a crew
    that already works a site, cash on a method that cannot carry it (PL-M3c)."""

    code = "logistics_rule"


class CouncilRuleError(SimError):
    """A council action breaks a rule: a holder below lieutenant rank or already holding a
    plaza, a plaza not held, a motion not open, a lobby already made, an action a plaza
    holder may not take (PL-M6)."""

    code = "council_rule"


class MotionNotFoundError(NotFoundError):
    """No council motion with that id (PL-M6)."""

    code = "motion_not_found"


class HeatNotFoundError(NotFoundError):  # PL-M5a
    code = "heat_not_found"


class CaseNotFoundError(NotFoundError):  # PL-M5b
    """No discovered case with that id."""

    code = "case_not_found"


class EnforcementRuleError(SimError):  # PL-M5b
    """A case response or an action on a suspect breaks a rule: the case is not discovered
    or not at a stage with that response, the member is the leader or not active, already
    cut out, or the cash does not cover counsel."""

    code = "enforcement_rule"


class RivalNotFoundError(NotFoundError):  # PL-M7a
    """No rival organisation with that id."""

    code = "rival_not_found"


class TextNotFoundError(NotFoundError):
    """PL-M8: no written text with that id."""

    code = "text_not_found"


class WarNotFoundError(NotFoundError):  # PL-M7b
    """No war (or alliance) with that id that the player is part of."""

    code = "war_not_found"


class ConflictRuleError(SimError):  # PL-M7b
    """A war or alliance action breaks a rule: the war has ended, the level or spending is
    out of range, no truce offer is pending, or the rival refuses the alliance."""

    code = "conflict_rule"


class ProducerNotFoundError(NotFoundError):  # PL-M7c
    """No producer with that id."""

    code = "producer_not_found"


class ImportRuleError(SimError):  # PL-M7c
    """An import purchase breaks a rule: no offer this month, a producer that refuses the
    player, a lane that does not serve the plaza, an import from that producer already in
    transit, or too little dirty cash for the toll."""

    code = "import_rule"


class AutomationRuleError(SimError):  # PL-M17
    """An Automation screen action breaks a rule: a member who may not own the area (only a
    seat holder, the second-in-command or an area lead may)."""

    code = "automation_rule"


class ResearchRuleError(SimError):  # PL-M11
    """A research action breaks a rule: research switched off, a node already known, not yet
    open or missing a prerequisite, a branch with a project running, a researcher who is not
    an active member, is the leader or is already researching."""

    code = "research_rule"


class InfluenceRuleError(SimError):  # PL-M16
    """A reach target breaks a rule: the plaza does not qualify, it has no such institution
    type, the level is outside 0-5, or the line is cooling down after an exposure."""

    code = "influence_rule"


class LeaderRuleError(SimError):  # PL-M18
    """A leader or family action breaks a rule: too little energy (the message names what is
    needed), no partner for family time, no adult heir to bring in, no burnout to answer, no
    warning to answer, or a campaign choice that is not open."""

    code = "leader_rule"


class LegitimacyRuleError(SimError):  # PL-M19
    """A legitimacy action breaks a rule: no group founded, a front already in or not in the
    group, a frozen business, one building or at its highest level, too little clean cash, a
    condition not yet met, or a review already running or not running."""

    code = "legitimacy_rule"


class SitdownRuleError(SimError):  # PL-M15
    """A sit-down breaks a rule: no one to sit down with, one already open or none open, a
    counterpart that is waiting or refusing, a move or fact that cannot be used, or a step not
    above the one agreed. The message names only what the player sees."""

    code = "sitdown_rule"


class ExitResultError(SimError):  # PL-M19
    """A result was asked for before there is one: no lawful exit made, or (for the score) the
    campaign still running."""

    code = "no_result_yet"
