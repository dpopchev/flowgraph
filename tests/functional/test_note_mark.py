"""The criterion of S-0102: a finding noted as open is listed with its mark by show and knowledge.

Run end to end on the files of a record in a temporary directory, through run() of the package.
"""

import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a developer lists the record"]
ADD_TERM = ["add", "term", "gate", "--means", "a check a landing runs"]
OPEN_NOTE = ["note", "S-0001", "--finding", "the queue is one file", "--open"]


def on_day(argv: list[str], cwd: Path, day: int = 1) -> Outcome:
    """Run the command in cwd on the files of its record, on that day of January 2026."""
    return fgraph(argv, cwd, datetime(2026, 1, day, tzinfo=UTC))


@pytest.fixture
def story(tmp_path: Path) -> Path:
    on_day(ADD_STORY, tmp_path)
    return tmp_path


def test_note_of_an_open_finding_exits_with_zero_and_says_noted(story: Path) -> None:
    outcome = on_day(OPEN_NOTE, story)
    assert (outcome.status, outcome.out) == (0, "noted S-0001\n")


def test_show_of_a_work_item_lists_an_open_finding_with_its_mark(story: Path) -> None:
    on_day(OPEN_NOTE, story)
    assert on_day(["show", "S-0001"], story).out.endswith(
        "Tasks (0)\nKnowledge (1)\n  finding  2026-01-01 UTC  the queue is one file  (open)\n"
    )


def test_knowledge_lists_an_open_finding_with_its_mark(story: Path) -> None:
    on_day(OPEN_NOTE, story)
    assert on_day(["knowledge"], story).out == (
        "2026-01-01 UTC  finding  S-0001#1  the queue is one file  (open)\n"
    )


def test_show_of_a_work_item_lists_a_standing_decision_with_its_mark(story: Path) -> None:
    on_day(["note", "S-0001", "--decision", "keep one store", "--standing"], story)
    assert on_day(["show", "S-0001"], story).out.endswith(
        "  decision  2026-01-01 UTC  keep one store  (standing)\n"
    )


def test_knowledge_of_a_kind_lists_an_open_deviation_with_its_mark(story: Path) -> None:
    on_day(["note", "S-0001", "--deviation", "a task was dropped", "--open"], story)
    assert on_day(["knowledge", "--kind", "deviation"], story).out.endswith("  (open)\n")


def test_show_of_a_feature_lists_a_standing_decision_with_its_mark(tmp_path: Path) -> None:
    on_day(ADD_FEATURE, tmp_path)
    on_day(["note", "F-0001", "--decision", "the budget is agreed", "--standing"], tmp_path)
    assert on_day(["show", "F-0001"], tmp_path).out.endswith(
        "Knowledge (1)\n  decision  2026-01-01 UTC  the budget is agreed  (standing)\n"
    )


def test_knowledge_lists_the_mark_before_the_term_the_line_is_about(story: Path) -> None:
    on_day(ADD_TERM, story)
    on_day([*OPEN_NOTE, "--about", "gate"], story)
    assert on_day(["knowledge"], story).out == (
        "2026-01-01 UTC  finding  S-0001#1  the queue is one file  (open)  (about gate)\n"
    )


def test_the_file_of_the_work_item_holds_the_mark_of_the_line(story: Path) -> None:
    on_day(OPEN_NOTE, story)
    held = tomllib.loads((story / ".fgraph" / "items" / "S-0001.toml").read_text())
    assert held["knowledge"][0]["mark"] == "open"


def test_show_of_a_work_item_lists_a_line_with_no_mark_as_before(story: Path) -> None:
    on_day(["note", "S-0001", "--finding", "the file holds it"], story)
    assert on_day(["show", "S-0001"], story).out.endswith(
        "  finding  2026-01-01 UTC  the file holds it\n"
    )


def test_the_file_of_a_line_with_no_mark_holds_no_other_key_than_before(story: Path) -> None:
    on_day(["note", "S-0001", "--finding", "the file holds it"], story)
    held = tomllib.loads((story / ".fgraph" / "items" / "S-0001.toml").read_text())
    assert set(held["knowledge"][0]) == {"kind", "text", "noted"}


def test_note_of_both_marks_is_refused_and_writes_nothing(story: Path) -> None:
    outcome = on_day(["note", "S-0001", "--finding", "a text", "--standing", "--open"], story)
    shown = on_day(["show", "S-0001"], story).out.splitlines()[-1]
    assert (outcome.status, shown) == (2, "Tasks (0)")
