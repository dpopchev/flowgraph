"""The rules for a term: the terms above it, its live lines, worded as text and as JSON."""

import json
from datetime import UTC, datetime

import pytest

from flowgraph.about.rules import RuleTerm
from flowgraph.about.term import (
    TermRules,
    term_items,
    term_json,
    term_rules,
    term_text,
    terms_above,
)
from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.task.model import TaskRow
from flowgraph.term.model import Term
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

NOW = datetime(2026, 1, 1, tzinfo=UTC)
TERMS = {
    "a": Term("a", "the first", NOW, part_of=("b",)),
    "b": Term("b", "the second", NOW, is_a=("c",)),
    "c": Term("c", "the third", NOW),
    "d": Term("d", "apart", NOW),
}


def line(ref: str, about: str) -> KnowledgeEntry:
    """A decision of that ref about that term."""
    return KnowledgeEntry("S-0001", "decision", NOW, f"text {ref}", about=[about], ref=ref)


def test_the_terms_above_are_walked_to_any_depth_nearest_first() -> None:
    assert [each.name for each in terms_above("a", TERMS)] == ["b", "c"]


def test_a_term_above_carries_its_relation_and_its_source() -> None:
    assert terms_above("a", TERMS)[1] == RuleTerm("c", "the third", "is a", "b")


def test_the_lines_are_those_about_the_term_and_the_terms_above() -> None:
    lines = [line("S-0001#1", "a"), line("S-0001#2", "d"), line("S-0001#3", "c")]
    assert [each.ref for each in term_rules("a", lines, TERMS).governed_by] == [
        "S-0001#3",
        "S-0001#1",
    ]


def test_no_line_and_no_item_print_the_one_line() -> None:
    assert term_text(TermRules("d", (), ())) == "no live line of the record is about d\n"


def test_a_line_prints_the_files_it_governs() -> None:
    entry = KnowledgeEntry(
        "S-0001", "decision", NOW, "text", about=["a"], governs=["x.py", "y.py"], ref="S-0001#1"
    )
    assert "  (governs x.py, y.py)\n" in term_text(TermRules("a", (entry,), ()))


def test_the_json_holds_five_keys() -> None:
    assert sorted(json.loads(term_json(TermRules("d", (), ())))) == [
        "governed_by",
        "items",
        "kind",
        "name",
        "terms",
    ]


def row(state: str, about: list[str], names: str = "") -> WorkItemRow:
    """A work item in that state about those terms, its one Task naming that text."""
    tasks = [TaskRow("T-0001", "title", names, "", "backlog")] if names else []
    return WorkItemRow("S-0001", "a title", state, created=NOW, about=about, tasks=tasks)


def test_a_work_item_about_the_term_is_listed_with_its_bucket() -> None:
    assert term_items("a", (), [row("backlog", ["a"])])[0].via == "about a"


def test_a_work_item_naming_a_governed_file_is_listed_with_the_file() -> None:
    assert term_items("a", ("x.py",), [row("started", [], "x.py")])[0].via == "names x.py"


def test_a_completed_work_item_is_not_listed() -> None:
    assert term_items("a", (), [row("completed", ["a"])]) == ()


def test_a_work_item_about_an_upper_term_alone_is_not_listed() -> None:
    assert term_items("a", (), [row("backlog", ["b"])]) == ()
