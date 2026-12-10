"""The text of fgraph show T-nnnn for a Task row of several lines: each later line sits under its first value."""

import pytest

from flowgraph.status.show_task import task_text
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemDetail

pytestmark = pytest.mark.view

UNDER = " " * 19
WORK = WorkItemDetail("S-0001", "a title", "started", "", [])


def test_the_later_lines_of_a_task_description_sit_at_the_column_of_its_first_value() -> None:
    task = TaskRow("T-0001", "a task", "an output", "d1\nd2\nd3", "backlog")
    assert f"  description      d1\n{UNDER}d2\n{UNDER}d3\n" in task_text(WORK, task)


def test_a_task_description_of_one_line_is_shown_as_before() -> None:
    task = TaskRow("T-0001", "a task", "an output", "d1", "backlog")
    assert "  description      d1\n" in task_text(WORK, task)
