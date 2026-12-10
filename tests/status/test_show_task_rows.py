"""The text of fgraph show for a Task row of several lines: each later line sits under its first value."""

import pytest

from flowgraph.status import show_text
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemDetail

pytestmark = pytest.mark.view

UNDER = " " * 21


def test_the_later_lines_of_a_task_description_sit_at_the_column_of_its_first_value() -> None:
    task = TaskRow("T-0001", "a task", "an output", "d1\nd2\nd3", "backlog")
    item = WorkItemDetail("S-0001", "a title", "started", "", [task], given="a", when="b", then="c")
    assert f"    description      d1\n{UNDER}d2\n{UNDER}d3\n" in show_text(item)


def test_a_task_row_of_one_line_is_shown_as_before() -> None:
    task = TaskRow("T-0001", "a task", "an output", "", "backlog")
    item = WorkItemDetail("S-0001", "a title", "started", "", [task])
    assert "    expected output  an output\n" in show_text(item)
