"""The player profile (PL-M9d sub-task 3): `<save_dir>/profiles/<PLAZA_PROFILE or default>.json`.

Ported from Tech Startup Tycoon's `backend/tst/profile/store.py` at `9b79e27` (M25). Changed:
the profile's name comes from `PLAZA_PROFILE`; it also records the saves started from New game
(slug and the save's token, so a reused name is a new save), the months already checked for
each, the guide's state per save, and the help pages seen; an unreadable file is moved aside as
`<name>.bad-<date>.json` (with a warning) instead of being overwritten.

Written atomically (a temporary file, then replace) under a lock. Never read by the game and
never inside a save: deleting a save keeps its achievements.
"""

from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

PROFILES_DIR: Final = "profiles"
DEFAULT_PROFILE: Final = "default"
VERSION: Final = 1
_LOCK = threading.Lock()
log = logging.getLogger(__name__)


def profile_name(raw: str | None = None) -> str:
    """`raw` or PLAZA_PROFILE (letters, digits, - and _, at most 40), else "default"."""
    value = raw if raw is not None else os.environ.get("PLAZA_PROFILE", DEFAULT_PROFILE)
    name = re.sub(r"[^A-Za-z0-9_-]", "", value)[:40]
    return name or DEFAULT_PROFILE


def profile_path(save_dir: Path, name: str | None = None) -> Path:
    return save_dir / PROFILES_DIR / f"{profile_name(name)}.json"


@dataclass
class Profile:
    """The file's contents. `earned`: achievement key -> {save, token, turn, date_label, real_date,
    start, difficulty, seen}. `saves`: save slug -> {token, start, handover_turn, checked_turn}
    for saves started from New game. `guide`: save token -> {on, step, done, skipped}.
    `help_seen`: help keys opened at least once."""

    name: str
    earned: dict[str, dict[str, Any]] = field(default_factory=dict)
    saves: dict[str, dict[str, Any]] = field(default_factory=dict)
    guide: dict[str, dict[str, Any]] = field(default_factory=dict)
    help_seen: list[str] = field(default_factory=list)
    games_started: int = 0

    def as_json(self) -> dict[str, Any]:
        return {
            "version": VERSION,
            "profile": self.name,
            "earned": self.earned,
            "saves": self.saves,
            "guide": self.guide,
            "help_seen": sorted(set(self.help_seen)),
            "games_started": self.games_started,
        }

    def eligible(self, slug: str, token: str) -> dict[str, Any] | None:
        """The record of a save started from New game with this token, else None."""
        rec = self.saves.get(slug)
        if rec is None or not token or rec.get("token") != token:
            return None
        return rec


def _aside(path: Path) -> None:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    target = path.with_name(f"{path.stem}.bad-{stamp}.json")
    try:
        os.replace(path, target)
        log.warning("profile %s could not be read; moved aside to %s", path, target.name)
    except OSError:
        log.warning("profile %s could not be read or moved aside", path)


def _read(path: Path, name: str) -> Profile:
    if not path.is_file():
        return Profile(name)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("not a mapping")
        return Profile(
            name,
            dict(raw.get("earned") or {}),
            dict(raw.get("saves") or {}),
            dict(raw.get("guide") or {}),
            list(raw.get("help_seen") or []),
            int(raw.get("games_started") or 0),
        )
    except (OSError, ValueError, TypeError):
        _aside(path)
        return Profile(name)


def _write(path: Path, profile: Profile) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.stem}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(profile.as_json(), f, indent=1, sort_keys=True)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def load(save_dir: Path, name: str | None = None) -> Profile:
    with _LOCK:
        return _read(profile_path(save_dir, name), profile_name(name))


def update(save_dir: Path, change: Callable[[Profile], None], name: str | None = None) -> Profile:
    """Read, change (a function of the Profile, in place) and write, under the lock."""
    path = profile_path(save_dir, name)
    with _LOCK:
        profile = _read(path, profile_name(name))
        before = json.dumps(profile.as_json(), sort_keys=True)
        change(profile)
        if json.dumps(profile.as_json(), sort_keys=True) != before:
            _write(path, profile)
        return profile


def record_save(
    save_dir: Path,
    slug: str,
    *,
    token: str,
    start: str,
    handover_turn: int,
    guide: bool,
    name: str | None = None,
) -> Profile:
    """A save started from New game: eligible for achievements from its handover month."""

    def _record(p: Profile) -> None:
        p.saves[slug] = {
            "token": token,
            "start": start,
            "handover_turn": handover_turn,
            "checked_turn": handover_turn - 1,
        }
        p.guide[token] = {"on": guide, "done": [], "skips": [], "skipped": False}
        p.games_started += 1

    return update(save_dir, _record, name)


def first_game(save_dir: Path, name: str | None = None) -> bool:
    """True until the profile has started a game (the guide is on by default then)."""
    return load(save_dir, name).games_started == 0


def mark_seen(save_dir: Path, keys: list[str], name: str | None = None) -> Profile:
    def _seen(p: Profile) -> None:
        for key in keys:
            if key in p.earned:
                p.earned[key]["seen"] = True

    return update(save_dir, _seen, name)


def mark_help_seen(save_dir: Path, key: str, name: str | None = None) -> Profile:
    def _seen(p: Profile) -> None:
        if key not in p.help_seen:
            p.help_seen.append(key)

    return update(save_dir, _seen, name)
