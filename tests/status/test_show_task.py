"""The text and JSON of fgraph show for one Task: its work item, title, state, output and check."""

import json

import pytest

from flowgraph.status.show_task import task_json, task_text
from flowgraph.task import TaskRow
from flowgraph.work_item import WorkItemDetail

pytestmark = pytest.mark.view

WORK = WorkItemDetail("S-0001", "a title", "started", "", [])


def test_a_task_is_shown_with_its_work_item_title_state_expected_output_and_check() -> None:
    task = TaskRow("T-0001", "a task", "an output", "", "backlog", check="true")
    assert task_text(WORK, task) == (
        "T-0001  a task\n"
        "  work item        S-0001  a title\n"
        "  state            backlog\n"
        "  expected output  an output\n"
        "  check            true\n"
    )


def test_a_completed_task_is_shown_with_its_commit() -> None:
    task = TaskRow("T-0001", "a task", "an output", "", "completed", commit="abc1234")
    assert "  commit           abc1234\n" in task_text(WORK, task)


def test_the_json_holds_the_task_with_the_id_of_its_work_item() -> None:
    task = TaskRow("T-0001", "a task", "an output", "", "backlog", check="true")
    assert json.loads(task_json(WORK, task)) == {
        "bucket": "backlog",
        "check": "true",
        "commit": None,
        "description": None,
        "expected_output": "an output",
        "guard": False,
        "id": "T-0001",
        "progress": [],
        "reason": None,
        "state": "backlog",
        "title": "a task",
        "waiting_on": None,
        "work_item": "S-0001",
    }
