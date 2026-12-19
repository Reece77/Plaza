"""The draft validator (PL-M8 sub-task 9; ADR PL-0008 section 6).

sim-core's `validate_draft` checks a draft's shape, effects, targets and caps; Plaza adds text
rules (`ContentRules.text_rule`) run on an event's title, body, choice labels and summary, and
on every text kind's words:

- every rule of the content-rules guard (`tools/content_rules/terms.yaml`, read once);
- the draft-only rules (`draft_rules.yaml`): steps and how-to phrasing, quantities with units,
  named methods, process words; injury, weapon and bodily-harm words and narrated acts; any word
  for a child, refused outright;
- **names**: every capitalised word not at the start of a sentence must be a name the facts
  carried (generated people, rivals, the organisation, its cells), a name the game's data uses
  (plazas, states, countries, markets, routes, products, precursors, suppliers, fronts), or a
  word of the game's own vocabulary; anything else rejects the draft (question 12).

A rejection's reason starts with its rule id, for the call log.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Final

import yaml
from simcore.events.content import ContentRules
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.events_month import content_rules as engine_rules

HERE: Final = Path(__file__).resolve().parent
TERMS: Final = HERE.parents[2] / "tools" / "content_rules" / "terms.yaml"
DRAFT_RULES: Final = HERE / "draft_rules.yaml"

# Capitalised words a draft may use mid-sentence: the game's own vocabulary and calendar.
VOCABULARY: Final = frozenset(
    {
        "I", "FND", "Inbox", "History", "Overview", "Investigations", "Council", "Settings",
        "World", "News", "Heat", "Books", "Territory", "Members", "Rivals", "Supply",
        "Logistics", "Agency", "Explain", "January", "February", "March", "April", "May",
        "June", "July", "August", "September", "October", "November", "December", "Monday",
        "Jan", "Feb", "Mar", "Apr", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
        "Q1", "Q2", "Q3", "Q4", "A", "B", "C", "D",
    }
)  # fmt: skip
NAME_KEYS: Final = frozenset({"name", "short_name", "label", "state", "title", "country"})
# A data file's bibliography (its `sources`) cites publishers, not names the game uses: its
# titles never widen what a draft may name (PL-M13: dossier v2's sources carry newspapers).
CITATION_KEYS: Final = frozenset({"sources"})
WORD: Final = re.compile(r"[A-Z][A-Za-z0-9'\u2019\-]*")
SENTENCE_START: Final = re.compile(r"(^|[.!?:;]\s+|\n\s*|[\"“(]\s*|-\s+)$")


@dataclass(frozen=True, slots=True)
class TextRule:
    id: str
    pattern: re.Pattern[str]


def _load(path: Path) -> tuple[TextRule, ...]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return tuple(TextRule(r["id"], re.compile(r["pattern"], re.IGNORECASE)) for r in raw["rules"])


@lru_cache(maxsize=1)
def text_rules() -> tuple[TextRule, ...]:
    """The guard's rules, then the draft-only ones."""
    return (*_load(TERMS), *_load(DRAFT_RULES))


def _strings(value: Any, key: str = "") -> Iterator[str]:
    if isinstance(value, str):
        if key in NAME_KEYS:
            yield value
    elif isinstance(value, dict):
        for k, v in value.items():
            if k not in CITATION_KEYS:
                yield from _strings(v, str(k))
    elif isinstance(value, list | tuple):
        for v in value:
            yield from _strings(v, key)


def name_words(names: Iterable[str]) -> frozenset[str]:
    return frozenset(w for n in names for w in WORD.findall(n))


@lru_cache(maxsize=4)
def _data_words(data: GameData) -> frozenset[str]:
    names: list[str] = []
    for section in data._set.names:  # every name the game data uses
        model = data._set._sections[section]
        names.extend(_strings(model.model_dump()))
    return name_words(names)


def text_problem(texts: Iterable[str], allowed: frozenset[str]) -> str | None:
    """The first rule a draft's words break, as `<rule id>: <match>`, else None."""
    for text in texts:
        for rule in text_rules():
            found = rule.pattern.search(text)
            if found:
                return f"{rule.id}: {found.group(0)!r}"
        for match in WORD.finditer(text):
            word = match.group(0)
            if word in allowed or word in VOCABULARY:
                continue
            if SENTENCE_START.search(text[: match.start()]):
                continue
            return f"real-name: {word!r} is not a name the facts or the game's data carry"
    return None


def allowed_words(data: GameData, fact_names: Iterable[str]) -> frozenset[str]:
    return _data_words(data) | name_words(fact_names)


def draft_rules(data: GameData, fact_names: Iterable[str]) -> ContentRules[CoreState]:
    """The engine's content rules plus the text rule for one prompt's facts."""
    rules = engine_rules()
    allowed = allowed_words(data, fact_names)

    @rules.text_rule
    def _words(state: CoreState, texts: tuple[str, ...]) -> str | None:
        return text_problem(texts, allowed)

    return rules
