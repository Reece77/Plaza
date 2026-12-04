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


class RouteNotFoundError(NotFoundError):
    """No route with that id in the catalogue, or not open (PL-M3c)."""

    code = "route_not_found"


class LogisticsRuleError(SimError):
    """A route action breaks a rule: closing a route with cargo or cash in transit, a crew
    that already works a site, cash on a method that cannot carry it (PL-M3c)."""

    code = "logistics_rule"
