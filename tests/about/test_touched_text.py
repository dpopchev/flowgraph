"""What a knowledge line touched, worded as text and as JSON (S-0177)."""

import json
from datetime import UTC, datetime
from typing import Any

import pytest

from flowgraph.about.touched import LineTouched, StartedOn, touched_json, touched_text
from flowgraph.across.knowledge_list import KnowledgeEntry

pytestmark = pytest.mark.view

NOW = datetime(2026, 1, 1, tzinfo=UTC)
LINE = KnowledgeEntry(
    "S-0001", "decision", NOW, "the gate holds a state", governs=["src/gate.py", "src/lane.py"]
)
LATER = KnowledgeEntry(
    "S-0001", "decision", NOW, "the gate holds no state", ref="S-0001#2", supersedes=["S-0001#1"]
)
STARTED = StartedOn("S-0002", "in-progress", "the second title", ("src/gate.py",))
WHOLE = LineTouched(
    KnowledgeEntry(
        "S-0001", "decision", NOW, "the gate holds a state", governs=LINE.governs, ref="S-0001#1"
    ),
    (LATER,),
    (STARTED,),
)


def document(touched: LineTouched) -> dict[str, Any]:
    return json.loads(touched_json(touched))


def test_a_line_superseded_and_started_on_prints_each_part() -> None:
    assert touched_text(WHOLE) == (
        "S-0001#1  the gate holds a state\n"
        "  superseded by (1)\n"
        "    S-0001#2  2026-01-01 UTC  the gate holds no state\n"
        "  governs (2)\n"
        "    src/gate.py\n"
        "    src/lane.py\n"
        "  started on them (1)\n"
        "    S-0002  in-progress  the second title  (names src/gate.py)\n"
    )


def test_a_line_with_no_superseding_line_leaves_its_heading_out() -> None:
    assert "superseded by" not in touched_text(LineTouched(WHOLE.line, (), (STARTED,)))


def test_a_line_with_no_started_work_item_leaves_its_heading_out() -> None:
    assert "started on them" not in touched_text(LineTouched(WHOLE.line, (LATER,), ()))


def test_the_json_loads_to_seven_keys() -> None:
    assert sorted(document(WHOLE)) == [
        "governs",
        "item",
        "kind",
        "ref",
        "started",
        "superseded_by",
        "text",
    ]


def test_a_started_work_item_loads_to_four_keys() -> None:
    assert document(WHOLE)["started"] == [
        {
            "bucket": "in-progress",
            "id": "S-0002",
            "names": ["src/gate.py"],
            "title": "the second title",
        }
    ]


def test_a_superseding_line_loads_to_the_nine_keys_of_a_line() -> None:
    assert len(document(WHOLE)["superseded_by"][0]) == 10
