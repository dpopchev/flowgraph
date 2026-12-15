"""A Risk with no Task is completed from Backlog: never started, no commit, its answer held."""

import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest
import tomli_w

from flowgraph.criterion import (
    NO_COMMIT,
    AnsweredHazard,
    Decision,
    RiskAnswer,
    make_hazard,
    make_scenario,
)
from flowgraph.risk import RISK, make_risk_id
from flowgraph.task import NotStartedError, make_task, make_task_id
from flowgraph.work_item import (
    NEVER_STARTED,
    CompletedWorkItem,
    NotVerifiableError,
    WorkItemFileError,
    append_task,
    completed_work_item,
    make_kind,
    make_work_item,
    make_work_item_id,
    read_work_item,
    read_work_item_rows,
    verified_work_item,
    work_item_path,
    work_item_row,
    write_work_item,
)

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ON = datetime(2026, 1, 2, 9, 0, 0, tzinfo=UTC)
ID = make_risk_id(1)
OPEN = make_work_item(ID, "The disk may fill", make_hazard("95%", "writes fail"), "", CREATED)
DECISION = Decision("it is kept", "accepted")
DONE = completed_work_item(OPEN, ON, NO_COMMIT, DECISION)


def test_a_risk_with_no_task_is_completed_from_backlog_never_started() -> None:
    assert (DONE.started, DONE.tasks, DONE.commit, DONE.completed) == (
        NEVER_STARTED,
        (),
        NO_COMMIT,
        ON,
    )


def test_the_criterion_of_the_completed_risk_holds_its_decision_and_its_answer() -> None:
    assert DONE.criterion == AnsweredHazard(
        "95%", "writes fail", "", "it is kept", RiskAnswer.ACCEPTED
    )


def test_a_risk_that_holds_a_task_is_refused_at_complete_naming_its_tasks() -> None:
    task = make_task(make_task_id(1), "a task", "an output", "", CREATED)
    with pytest.raises(NotStartedError, match=r"^R-0001 holds Tasks: only a Risk with no Task"):
        completed_work_item(append_task(OPEN, task), ON, NO_COMMIT, DECISION)


def test_a_work_item_of_another_kind_in_backlog_is_still_refused_at_complete() -> None:
    story = make_work_item(
        make_work_item_id(make_kind("Chore", "a", "CH"), 1),
        "t",
        make_scenario("a", "b", "c"),
        "",
        CREATED,
    )
    with pytest.raises(NotStartedError, match=r"^CH-0001 is in Backlog: start it first$"):
        completed_work_item(story, ON, NO_COMMIT)


def test_the_file_of_a_completed_risk_holds_no_started_time_and_is_read_back(
    tmp_path: Path,
) -> None:
    write_work_item(tmp_path, DONE)
    held = tomllib.loads(work_item_path(tmp_path, ID).read_text("utf-8"))
    assert (sorted(held), read_work_item(tmp_path, ID)) == (
        ["completed", "created", "criterion", "id", "state", "title"],
        DONE,
    )


def test_the_row_of_a_completed_risk_holds_no_started_time_and_no_flow() -> None:
    row = work_item_row(DONE)
    assert (row.state, row.started, row.completed, row.commit) == ("completed", None, ON, "")


def test_the_rows_read_from_the_file_of_a_completed_risk_hold_no_started_time(
    tmp_path: Path,
) -> None:
    write_work_item(tmp_path, DONE)
    assert [(row.id, row.started) for row in read_work_item_rows(tmp_path, RISK)] == [
        ("R-0001", None)
    ]


@pytest.mark.parametrize("shape", ["a task", "a story"])
def test_a_completed_file_with_no_started_time_is_refused_unless_it_is_a_risk_with_no_task(
    shape: str, tmp_path: Path
) -> None:
    write_work_item(tmp_path, DONE)
    held = tomllib.loads(work_item_path(tmp_path, ID).read_text("utf-8"))
    if shape == "a task":
        held["tasks"] = [
            {
                "id": "T-0001",
                "state": "completed",
                "title": "t",
                "expected_output": "o",
                "created": CREATED,
                "started": CREATED,
                "completed": ON,
            }
        ]
    else:
        held["criterion"] = {"given": "a", "when": "b", "then": "c"}
    work_item_path(tmp_path, ID).write_text(tomli_w.dumps(held), encoding="utf-8")
    with pytest.raises(WorkItemFileError, match=r"R-0001\.toml holds no Risk"):
        read_work_item_rows(tmp_path, RISK)


def test_the_answer_of_a_closing_is_refused_for_a_completed_risk_as_for_a_spike() -> None:
    assert isinstance(DONE, CompletedWorkItem)
    with pytest.raises(NotVerifiableError, match=r"^R-0001 is a Risk: fgraph verify takes"):
        verified_work_item(DONE, "seen", ON)
