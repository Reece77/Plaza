"""The `research` sub-state (PL-M11; ADR PL-0014).

- `known`: the nodes the player's organisation has researched, with the month each completed
  (founding nodes known by date are not stored: they are read from the calendar).
- `projects`: the player's projects, one row a node it has worked on, sorted by node key. At
  most one per branch is `active`; a stopped project keeps its progress and payments.
- `rival_known`, `rival_projects`: the same for the rival organisations, keyed by the rival's
  entity id. Hidden (SC-0008): views show only a band per branch.

The empty sub-state is the v1 game: nothing researched, nothing paid, nothing drawn.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.kernel.hidden import hidden_field

BP: Final = 10_000  # tunable-exempt: basis points


@dataclass(frozen=True, slots=True)
class Known:
    """A node an organisation knows, and the month its project completed."""

    org_id: int
    node: str
    turn: int


@dataclass(frozen=True, slots=True)
class Project:
    """An organisation's work on one node."""

    org_id: int
    node: str
    branch: str
    started_turn: int
    progress_bp: int = 0  # paid months x their speed; complete at months x 10,000
    paid_cents: int = 0
    researcher_id: int | None = None  # the player's only; rivals have none
    active: bool = True


def _sorted_known(rows: list[Known]) -> tuple[Known, ...]:
    return tuple(sorted(rows, key=lambda k: (k.org_id, k.node)))


def _sorted_projects(rows: list[Project]) -> tuple[Project, ...]:
    return tuple(sorted(rows, key=lambda p: (p.org_id, p.node)))


@dataclass(frozen=True, slots=True)
class Research:
    known: tuple[Known, ...] = ()
    projects: tuple[Project, ...] = ()
    rival_known: tuple[Known, ...] = hidden_field(default=())
    rival_projects: tuple[Project, ...] = hidden_field(default=())

    @property
    def empty(self) -> bool:
        return not (self.known or self.projects or self.rival_known or self.rival_projects)

    def known_of(self, org_id: int, rival: bool = False) -> tuple[Known, ...]:
        rows = self.rival_known if rival else self.known
        return tuple(k for k in rows if k.org_id == org_id)

    def knows(self, org_id: int, node: str, rival: bool = False) -> bool:
        rows = self.rival_known if rival else self.known
        return any(k.org_id == org_id and k.node == node for k in rows)

    def projects_of(self, org_id: int, rival: bool = False) -> tuple[Project, ...]:
        rows = self.rival_projects if rival else self.projects
        return tuple(p for p in rows if p.org_id == org_id)

    def project(self, org_id: int, node: str, rival: bool = False) -> Project | None:
        rows = self.rival_projects if rival else self.projects
        return next((p for p in rows if p.org_id == org_id and p.node == node), None)

    def active_in(self, org_id: int, branch: str, rival: bool = False) -> Project | None:
        return next(
            (p for p in self.projects_of(org_id, rival) if p.branch == branch and p.active),
            None,
        )

    def researchers(self) -> frozenset[int]:
        """The player's members working an active project."""
        return frozenset(
            p.researcher_id for p in self.projects if p.active and p.researcher_id is not None
        )

    def with_project(self, project: Project, rival: bool = False) -> Research:
        rows = self.rival_projects if rival else self.projects
        kept = [p for p in rows if not (p.org_id == project.org_id and p.node == project.node)]
        out = _sorted_projects([*kept, project])
        return replace(self, rival_projects=out) if rival else replace(self, projects=out)

    def without_project(self, org_id: int, node: str, rival: bool = False) -> Research:
        rows = self.rival_projects if rival else self.projects
        out = tuple(p for p in rows if not (p.org_id == org_id and p.node == node))
        return replace(self, rival_projects=out) if rival else replace(self, projects=out)

    def with_known(self, known: Known, rival: bool = False) -> Research:
        rows = self.rival_known if rival else self.known
        out = _sorted_known([*rows, known])
        return replace(self, rival_known=out) if rival else replace(self, known=out)

    def without_org(self, org_id: int) -> Research:
        """A collapsed rival's research leaves with it."""
        return replace(
            self,
            rival_known=tuple(k for k in self.rival_known if k.org_id != org_id),
            rival_projects=tuple(p for p in self.rival_projects if p.org_id != org_id),
        )
