"""Presentation errors (PL-M9d). Outside `plaza.sim`; the API maps each to a status."""

from __future__ import annotations

from simcore.kernel.errors import SimError


class NotGameOverError(SimError):
    """The downfall page waits for the game's end."""

    code = "not_game_over"


class UnknownStartError(SimError):
    code = "unknown_start"


class JobNotFoundError(SimError):
    code = "job_not_found"
