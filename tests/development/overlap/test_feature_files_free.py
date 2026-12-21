"""The start of a Feature is refused for a file its first work item names that a started one holds.

The rows are plain data; the store of the check holds them as the record of a repository does.
"""

from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.development.overlap import FilesHeldError, check_feature_files_free
from flowgraph.store.store import Store
from flowgraph.story import STORY
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemRow

pytestmark = pytest.mark.command

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
SHARED_PATHS = ("README.md", "docs/")
LINE = (
    "F-0001 cannot start: its work item S-0002 names src/a.py, which the Tasks of S-0001,"
    " started, name too: land S-0001 first, or name src/a.py after Read only: in a Task that"
    " does not change it"
)


def row(item: str, state: str, output: str) -> WorkItemRow:
    """A work item of that state with one Task whose expected output is that text."""
    task = TaskRow("T-0001", "a task title", output, "", "backlog")
    return WorkItemRow(item, "a title", state, created=CREATED, tasks=[task])


def holding(rows: list[WorkItemRow]) -> Store:
    """The store of a record whose Stories are those rows."""

    def never(*_: object) -> Never:
        raise AssertionError("the check asks nothing here")

    return Store(
        find_work_item_rows=lambda kind: rows if kind == STORY else [],
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )


STARTED = row("S-0001", "started", "changed: src/a.py")
SHARED = [STARTED, row("S-0002", "backlog", "changed: src/a.py")]
ANOTHER = [STARTED, row("S-0002", "backlog", "changed: README.md")]


def test_a_first_work_item_sharing_a_source_file_is_refused() -> None:
    with pytest.raises(FilesHeldError, match=r"src/a\.py"):
        check_feature_files_free("F-0001", "S-0002", holding(SHARED), SHARED_PATHS)


def test_the_refusal_names_the_feature_the_file_and_the_started_work_item() -> None:
    with pytest.raises(FilesHeldError) as refused:
        check_feature_files_free("F-0001", "S-0002", holding(SHARED), SHARED_PATHS)
    assert str(refused.value) == LINE


def test_a_first_work_item_naming_another_file_passes() -> None:
    assert check_feature_files_free("F-0001", "S-0002", holding(ANOTHER), SHARED_PATHS) is None
