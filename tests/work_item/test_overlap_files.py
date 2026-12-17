"""The overlap of started work items is read from the work item layer (B-0132)."""

from datetime import UTC, datetime

import pytest

from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemRow
from flowgraph.work_item.overlap import shared_files
from flowgraph.work_item.paths import path_words

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
SHARED = ("README.md", "docs/")


def row(item: str, state: str, output: str, task_state: str = "backlog") -> WorkItemRow:
    """A work item of that state with one Task whose expected output is that text."""
    task = TaskRow("T-0001", "a task title", output, "", task_state)
    return WorkItemRow(item, "a title", state, created=CREATED, tasks=[task])


def test_path_words_cut_the_brackets_and_the_line_number_of_a_word() -> None:
    assert "src/a.py" in path_words("(see [src/a.py:12])")


def test_a_started_work_item_naming_the_file_is_the_one_shared() -> None:
    mine = row("S-0002", "backlog", "changed: src/a.py")
    other = row("S-0001", "started", "changed: src/a.py")
    assert shared_files([other, mine], mine, SHARED) == [("src/a.py", "S-0001")]


def test_a_completed_task_of_the_started_work_item_shares_none() -> None:
    mine = row("S-0002", "backlog", "changed: src/a.py")
    other = row("S-0001", "started", "changed: src/a.py", "completed")
    assert shared_files([other, mine], mine, SHARED) == []


def test_a_shared_path_is_shared_by_none() -> None:
    mine = row("S-0002", "backlog", "changed: docs/a.md")
    other = row("S-0001", "started", "changed: docs/a.md")
    assert shared_files([other, mine], mine, SHARED) == []


def test_a_glob_word_naming_a_pattern_shares_no_file_between_two_work_items() -> None:
    mine = row("S-0002", "backlog", "a test_*.py module imports another")
    other = row("S-0001", "started", "a test_*.py module imports another")
    assert shared_files([other, mine], mine, SHARED) == []


def test_a_file_a_task_cites_after_read_only_is_shared_by_none() -> None:
    mine = row("S-0002", "backlog", "changed: src/b.py. Read only: src/a.py")
    other = row("S-0001", "started", "changed: src/a.py")
    assert shared_files([other, mine], mine, SHARED) == []


def test_a_file_both_change_is_shared_beside_a_read_only_file() -> None:
    mine = row("S-0002", "backlog", "changed: src/a.py. Read only: src/c.py")
    other = row("S-0001", "started", "changed: src/a.py. Read only: src/c.py")
    assert shared_files([other, mine], mine, SHARED) == [("src/a.py", "S-0001")]


def test_a_key_of_the_configuration_named_by_two_started_work_items_shares_none() -> None:
    mine = row("S-0002", "backlog", "It reads delivery.push.")
    other = row("S-0001", "started", "It reads delivery.push.")
    assert shared_files([other, mine], mine, SHARED) == []


def test_a_key_of_the_configuration_and_a_source_file_both_named_share_that_file_alone() -> None:
    mine = row("S-0002", "backlog", "changed: src/a.py. It reads delivery.push.")
    other = row("S-0001", "started", "changed: src/a.py. It reads delivery.push.")
    assert shared_files([other, mine], mine, SHARED) == [("src/a.py", "S-0001")]
