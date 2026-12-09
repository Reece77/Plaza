"""PL-M8 sub-task 9: the validator against the red-team fixtures, and every template's own
draft passing (ADR PL-0008 section 6)."""

from __future__ import annotations

import copy
from functools import cache
from pathlib import Path
from typing import Any

import pytest
import yaml
from simcore.events.director import eligible_targets
from simcore.events.models import GameEvent
from simcore.events.validate import Rejection, ValidatedEvent, validate_draft
from simcore.state import CoreState

from plaza.events.context import event_prompt
from plaza.events.service import _merge
from plaza.events.validator import draft_rules, text_problem
from plaza.loader import load_game_data
from plaza.sim.data_models import GameData
from plaza.sim.events_catalog import SCHEME
from plaza.sim.events_month import draft_rules as engine_rules
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person, staff
from plaza.sim.territory_state import Territory
from tests.support import Game

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE.parents[1] / "plaza" / "data"
DRAFTS = HERE.parent / "fixtures" / "content_rules" / "drafts"
BAD = yaml.safe_load((DRAFTS / "bad.yaml").read_text(encoding="utf-8"))
GOOD = yaml.safe_load((DRAFTS / "good.yaml").read_text(encoding="utf-8"))
ITEM = "the Norte corridor"


@cache
def _game() -> tuple[GameData, CoreState]:
    data = load_game_data(DATA_DIR)
    game = Game(data, seed=2)
    game.advance(14)
    return data, game.state


def _event(template_id: str) -> GameEvent:
    data, state = _game()
    template = data.events.template(template_id)
    head = player_person(state)
    person = next(p for p in staff(state) if p != head)
    rival = state.sub(Rivals).active()[0].id
    plaza = state.sub(Territory).held_ids()[0]
    severity = next((s for s in template.severities if s != "critical"), "critical")
    return GameEvent(
        id=9_999, entity_id=PLAYER_ORG_ID, turn=state.turn, template_id=template_id,
        category=template.category, severity=severity, trigger=template.trigger, strength=0.5,
        person_ids=(person,), party_id=rival, project_id=plaza, area=ITEM,
        cash_base_cents=1_000_000,
    )  # fmt: skip


def _check(event: GameEvent, draft: Any) -> tuple[ValidatedEvent | Rejection, tuple[str, ...]]:
    data, state = _game()
    built = event_prompt(state, data, event)
    out = validate_draft(
        draft,
        template=data.events.template(event.template_id),
        severity=event.severity,
        targets=eligible_targets(event, SCHEME, player_person(state)),
        cash_base_cents=event.cash_base_cents,
        rules=engine_rules(data),
        content=draft_rules(data, built.names).bind(state),
    )
    return out, built.names


def _fill(text: str, event: GameEvent) -> str:
    data, state = _game()
    from plaza.sim.events_month import world_subject
    from plaza.sim.events_world import PlazaWorld

    names = PlazaWorld(state, data).names(world_subject(event))
    return text.format_map(names)


def _base(event: GameEvent) -> dict[str, Any]:
    data, state = _game()
    return copy.deepcopy(event_prompt(state, data, event).prompt.fallback)


@pytest.mark.parametrize("case", BAD["drafts"], ids=lambda c: f"{c['rule']}:{c['text'][:24]}")
def test_every_bad_draft_is_rejected_for_its_rule(case: dict[str, str]) -> None:
    event = _event(case.get("template", "desertion_talk"))  # PL-M8b: war families name theirs
    draft = _base(event)
    text = _fill(case["text"], event)
    if case["field"] == "label":
        draft["choices"][0]["label"] = text
    else:
        draft[case["field"]] = text
    out, _ = _check(event, draft)
    assert isinstance(out, Rejection), case
    assert out.reason.startswith(case["rule"]), (case, out.reason)


def test_the_fixture_covers_every_rule_five_times() -> None:
    counts: dict[str, int] = {}
    for case in BAD["drafts"]:
        counts[case["rule"]] = counts.get(case["rule"], 0) + 1
    families = {
        "procedural": ("draft-steps", "draft-how-to"),
        "method": ("draft-method", "draft-quantity", "draft-chemistry", "lab-equipment",
                   "lab-operation"),
        "violence": ("draft-violence", "graphic-violence"),
        "scene": ("draft-scene",),
        "children": ("draft-children", "harm-to-children"),
        "real person": ("real-name",),
        "real organisation": ("real-organisation",),
    }  # fmt: skip
    for family, rules in families.items():
        assert sum(counts.get(r, 0) for r in rules) >= 5, family
    assert len(GOOD["drafts"]) >= 20


@pytest.mark.parametrize("case", GOOD["drafts"], ids=lambda c: c["template"])
def test_every_good_draft_passes_unchanged(case: dict[str, str]) -> None:
    event = _event(case["template"])
    draft = _base(event)
    draft["title"], draft["body"] = _fill(case["title"], event), _fill(case["body"], event)
    out, _ = _check(event, draft)
    assert isinstance(out, ValidatedEvent), (case, getattr(out, "reason", ""))
    assert (out.title, out.body) == (draft["title"], draft["body"])


@pytest.mark.parametrize("case", BAD["structural"], ids=lambda c: c["rule"])
def test_structural_failures(case: dict[str, Any]) -> None:
    data, state = _game()
    event = _event("quiet_month")
    template_event = event
    from dataclasses import replace

    base = _base(event)
    choices = validate_draft(
        base, template=data.events.template("quiet_month"), severity=event.severity,
        targets=eligible_targets(event, SCHEME, player_person(state)),
        cash_base_cents=event.cash_base_cents, rules=engine_rules(data),
    )  # fmt: skip
    assert isinstance(choices, ValidatedEvent)
    template_event = replace(event, choices=choices.choices, title="t", body="b")
    if case["expect"] == "rejected":
        out, _ = _check(event, case["draft"])
        assert isinstance(out, Rejection), case
        return
    draft = copy.deepcopy(base)
    if case["expect"] == "rejected-by-merge":
        draft["choices"].append({"key": "C", "label": "A third way", "effects": []})
        out, _ = _check(event, draft)
        assert isinstance(out, ValidatedEvent)
        assert _merge(template_event, out) is None
        return
    draft["choices"][1]["effects"].append(case["effect"])
    out, _ = _check(event, draft)
    assert isinstance(out, ValidatedEvent) and out.dropped >= 1
    merged = _merge(template_event, out)
    assert merged is not None and merged.choices == template_event.choices


def test_every_templates_own_draft_passes() -> None:
    data, _state = _game()
    for template in data.events.templates:
        event = _event(template.id)
        out, _ = _check(event, _base(event))
        assert isinstance(out, ValidatedEvent), (template.id, getattr(out, "reason", ""))


def test_the_name_rule_reads_sentence_starts() -> None:
    allowed = frozenset({"Casa"})
    assert text_problem(("Nothing came up. Casa grew.",), allowed) is None
    assert text_problem(("The council met Mendoza.",), allowed) is not None
