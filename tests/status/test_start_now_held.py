"""The lines status names as able to start are the ones fgraph start would take (B-0132).

A Backlog work item whose Tasks name a file a started work item names is not listed, nor is a
second one that names a file the first one, taken, names. A shared path is shared by none.
"""

from datetime import UTC, datetime

import pytest

from flowgraph.status.next import NextOnly, Within, start_now_ids, with_start_now
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.view

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
SHARED = ("README.md", "docs/")


def row(item: str, state: str, output: str) -> WorkItemRow:
    """A work item of that state with one Task, not completed, whose expected output is the text."""
    task = TaskRow("T-0001", "a task title", output, "", "backlog")
    return WorkItemRow(item, "a title", state, created=CREATED, tasks=[task])


def test_a_backlog_item_naming_a_started_items_file_is_not_listed() -> None:
    rows = [row("S-0001", "started", "changed: src/a.py"), row("S-0002", "backlog", "src/a.py")]
    assert start_now_ids(with_start_now(rows, Within(3, shared=SHARED), 1)) == []


def test_off_the_development_the_next_is_not_one_that_a_started_item_holds() -> None:
    rows = [
        row("S-0001", "started", "src/a.py"),
        row("S-0002", "backlog", "src/a.py"),
        row("S-0003", "backlog", "src/b.py"),
    ]
    listed = with_start_now(rows, NextOnly(shared=SHARED), 1)
    assert start_now_ids(listed) == ["S-0003"]


def test_of_two_backlog_items_naming_one_file_only_the_first_is_listed() -> None:
    rows = [row("S-0001", "backlog", "src/a.py"), row("S-0002", "backlog", "src/a.py")]
    assert start_now_ids(with_start_now(rows, Within(3, shared=SHARED), 0)) == ["S-0001"]


def test_a_shared_path_holds_no_item_back() -> None:
    rows = [row("S-0001", "started", "changed: docs/a.md"), row("S-0002", "backlog", "docs/a.md")]
    assert start_now_ids(with_start_now(rows, Within(3, shared=SHARED), 1)) == ["S-0002"]
