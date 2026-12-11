"""The text of the brief of a work item: the text of show, then each section that holds a line."""

from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.brief.model import Brief, FeatureBrief, Superseded, TermLine
from flowgraph.brief.text import brief_text
from flowgraph.knowledge.model import KnowledgeRow
from flowgraph.status.show import show_text
from flowgraph.work_item.views import WorkItemDetail

pytestmark = pytest.mark.view

NOW = datetime(2026, 1, 1, tzinfo=UTC)
DETAIL = WorkItemDetail("S-0002", "a title", "started", "", [], given="a", when="b", then="c")
BARE = Brief(DETAIL, None, None, None, (), ())
FEATURE = FeatureBrief(
    "F-0001",
    "in-progress",
    "a feature",
    "what it holds",
    (KnowledgeRow("decision", NOW, "one gate", ["gate"], ["src/gate.py"], "standing"),),
)
GOVERNING = KnowledgeEntry(
    "S-0001", "decision", NOW, "no state", governs=["src/gate.py"], mark="standing", ref="S-0001#2"
)


def test_a_brief_with_nothing_beside_its_work_item_is_exactly_the_text_of_show() -> None:
    assert brief_text(BARE) == show_text(DETAIL)


def test_the_brief_of_a_bug_lists_its_steps_and_what_it_was_seen_on() -> None:
    detail = WorkItemDetail(
        "B-0001",
        "a title",
        "started",
        "",
        [],
        observed="it fails",
        expected="it holds",
        steps="run it",
        seen_on="fgraph 0.37.0",
    )
    shown = brief_text(Brief(detail, None, None, None, (), ()))
    assert shown.splitlines()[3:6] == [
        "  expected     it holds",
        "  steps        run it",
        "  seen on      fgraph 0.37.0",
    ]


def test_the_brief_of_a_bug_shows_the_later_lines_of_its_steps_under_the_first() -> None:
    detail = WorkItemDetail(
        "B-0001", "a title", "started", "", [], observed="it fails", steps="one\ntwo"
    )
    shown = brief_text(Brief(detail, None, None, None, (), ()))
    assert shown.splitlines()[3:5] == ["  steps        one", "               two"]


def test_the_worktree_lists_the_branch_and_the_path() -> None:
    brief = Brief(DETAIL, "wi/S-0002-a", Path("/w/S-0002-a"), None, (), ())
    assert brief_text(brief).removeprefix(show_text(DETAIL)) == (
        "Worktree\n  branch       wi/S-0002-a\n  path         /w/S-0002-a\n"
    )


def test_a_branch_with_no_worktree_lists_the_branch_alone() -> None:
    brief = Brief(DETAIL, "wi/S-0002-a", None, None, (), ())
    assert brief_text(brief).removeprefix(show_text(DETAIL)) == (
        "Worktree\n  branch       wi/S-0002-a\n"
    )


def test_the_feature_lists_its_id_bucket_title_description_and_knowledge() -> None:
    brief = Brief(DETAIL, None, None, FEATURE, (), ())
    assert brief_text(brief).removeprefix(show_text(DETAIL)) == (
        "Feature\n"
        "  F-0001  in-progress  a feature\n"
        "  description  what it holds\n"
        "  Knowledge (1)\n"
        "    decision  2026-01-01 UTC  F-0001#1  one gate"
        "  (standing)  (about gate)  (governs src/gate.py)\n"
    )


def test_a_feature_line_lists_its_ref_and_mark() -> None:
    brief = Brief(DETAIL, None, None, FEATURE, (), ())
    assert "    decision  2026-01-01 UTC  F-0001#1  one gate  (standing)" in brief_text(brief)


def test_a_superseded_feature_line_ends_with_the_refs_that_supersede_it() -> None:
    line = KnowledgeRow("finding", NOW, "old", superseded_by=["F-0001#2"])
    brief = Brief(DETAIL, None, None, FeatureBrief("F-0001", "backlog", "f", "", (line,)), (), ())
    assert "F-0001#1  old  (superseded by F-0001#2)\n" in brief_text(brief)


def test_a_feature_with_no_description_and_no_knowledge_lists_its_line_alone() -> None:
    brief = Brief(
        DETAIL, None, None, FeatureBrief("F-0001", "backlog", "a feature", "", ()), (), ()
    )
    assert brief_text(brief).removeprefix(show_text(DETAIL)) == (
        "Feature\n  F-0001  backlog  a feature\n"
    )


def test_the_governing_lines_are_listed_under_governed_by() -> None:
    brief = Brief(DETAIL, None, None, None, (GOVERNING,), ())
    assert brief_text(brief).removeprefix(show_text(DETAIL)) == (
        "Governed by\n  decision  2026-01-01 UTC  S-0001#2  no state  (standing)\n"
    )


def test_a_governing_line_lists_its_ref_and_mark() -> None:
    brief = Brief(DETAIL, None, None, None, (GOVERNING,), ())
    assert "  decision  2026-01-01 UTC  S-0001#2  no state  (standing)\n" in brief_text(brief)


def test_the_terms_are_listed_with_their_count_and_meaning() -> None:
    brief = Brief(DETAIL, None, None, None, (), (TermLine("gate", "a check"),))
    assert brief_text(brief).removeprefix(show_text(DETAIL)) == "Terms (1)\n  gate  a check\n"


def test_a_line_superseded_since_the_start_is_listed_right_after_governed_by() -> None:
    brief = Brief(
        DETAIL, None, None, None, (GOVERNING,), (), (Superseded("S-0001#1", "S-0001#2", NOW),)
    )
    assert brief_text(brief).removeprefix(show_text(DETAIL)) == (
        "Governed by\n  decision  2026-01-01 UTC  S-0001#2  no state  (standing)\n"
        "Superseded since its start\n  S-0001#1 superseded by S-0001#2 on 2026-01-01 UTC\n"
    )


def test_a_brief_with_no_line_superseded_prints_no_section() -> None:
    assert "Superseded" not in brief_text(BARE)


def test_the_day_of_a_line_of_the_feature_is_in_the_zone_given() -> None:
    late = datetime(2026, 1, 1, 23, 30, tzinfo=UTC)
    feature = FeatureBrief(
        "F-0001", "in-progress", "a feature", "", (KnowledgeRow("decision", late, "one gate"),)
    )
    shown = brief_text(Brief(DETAIL, None, None, feature, (), ()), ZoneInfo("Europe/Sofia"))
    assert "decision  2026-01-02 EET  F-0001#1" in shown
