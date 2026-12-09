"""The rules that hold for a file, worded as text and as JSON."""

import json
from datetime import UTC, datetime
from typing import Any

import pytest

from flowgraph.about.rules import Rules, RuleTerm, rules_json, rules_text
from flowgraph.across.knowledge_list import KnowledgeEntry

pytestmark = pytest.mark.view

NOW = datetime(2026, 1, 1, tzinfo=UTC)
LINE = KnowledgeEntry(
    "S-0001", "decision", NOW, "the gate holds no state", governs=["src/gate.py"], ref="S-0001#2"
)
GATE = RuleTerm("gate", "a check before a landing", "about", "S-0001#2")
LANE = RuleTerm("lane", "a path of work at one time", "part of", "gate")
FULL = Rules("src/gate.py", (LINE,), (GATE, LANE))
TEXT = (
    "Governed by\n"
    "  decision  2026-01-01 UTC  S-0001#2  the gate holds no state\n"
    "Terms\n"
    "  gate  a check before a landing  (S-0001#2 about gate)\n"
    "  lane  a path of work at one time  (gate part of lane)\n"
)


def loaded(rules: Rules) -> dict[str, Any]:
    """The JSON of the rules, loaded."""
    return json.loads(rules_json(rules))


def test_a_line_and_two_terms_print_the_text_of_the_criterion() -> None:
    assert rules_text(FULL) == TEXT


def test_a_line_and_no_term_leave_terms_out() -> None:
    assert "Terms" not in rules_text(Rules("src/gate.py", (LINE,), ()))


def test_no_line_prints_the_one_line() -> None:
    assert rules_text(Rules("src/gate.py", (), ())) == (
        "no live line of the record governs src/gate.py\n"
    )


def test_the_json_holds_four_keys() -> None:
    assert sorted(loaded(FULL)) == ["governed_by", "kind", "path", "terms"]


def test_a_term_in_the_json_holds_from_meaning_name_and_relation() -> None:
    assert loaded(FULL)["terms"][0] == {
        "from": "S-0001#2",
        "meaning": "a check before a landing",
        "name": "gate",
        "relation": "about",
    }


def test_the_json_names_the_kind_file() -> None:
    assert loaded(FULL)["kind"] == "file"


def test_the_json_lists_each_line_by_its_ref() -> None:
    assert [part["ref"] for part in loaded(FULL)["governed_by"]] == ["S-0001#2"]


def test_two_calls_give_the_same_bytes() -> None:
    assert rules_json(FULL) == rules_json(FULL)
