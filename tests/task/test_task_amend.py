"""The amend of a Task in Backlog: each part rewritten alone or with others, the rest as it was."""

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from flowgraph.criterion import EmptyPartError, make_commit
from flowgraph.task import (
    BlockedError,
    CompletedAlreadyError,
    Guard,
    GuardError,
    RedFirst,
    StartedAlreadyError,
    TaskAmendment,
    TaskRemovedError,
    TaskState,
    amended_task,
    blocked_task,
    completed_task,
    make_task,
    make_task_id,
    removed_task,
    started_task,
)

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ON = datetime(2026, 1, 2, 9, 0, 0, tzinfo=UTC)
ID = make_task_id(1)
TASK = make_task(ID, "a task", "an output", "how", CREATED, "make test")
BEGUN = started_task(TASK, ON)
DONE = completed_task(BEGUN, ON, make_commit("abc1234"))
HELD = blocked_task(BEGUN, "no key", "developer", ON)
BACKLOG_ALONE = "its title, its output and its check are amended in Backlog alone"
STARTED_ALONE = "its title and its check are amended in Backlog alone"


@pytest.mark.parametrize(
    ("amendment", "expected"),
    [
        (TaskAmendment(title="another"), replace(TASK, title="another")),
        (TaskAmendment(expected_output="another"), replace(TASK, expected_output="another")),
        (TaskAmendment(check="make lint"), replace(TASK, check=RedFirst("make lint"))),
        (TaskAmendment(description="why"), replace(TASK, description="why")),
    ],
    ids=["title", "output", "check", "description"],
)
def test_each_part_given_alone_is_rewritten_and_the_rest_is_kept(
    amendment: TaskAmendment, expected: TaskState
) -> None:
    assert amended_task(TASK, amendment) == expected


def test_several_parts_given_together_are_rewritten() -> None:
    amendment = TaskAmendment(title="another", expected_output="other output")
    assert amended_task(TASK, amendment) == replace(
        TASK, title="another", expected_output="other output"
    )


def test_a_blank_description_clears_it() -> None:
    assert amended_task(TASK, TaskAmendment(description=" ")).description == ""


@pytest.mark.parametrize(
    ("amendment", "part"),
    [
        (TaskAmendment(title=" "), "title"),
        (TaskAmendment(expected_output=""), "output"),
        (TaskAmendment(check=" "), "check"),
    ],
    ids=["title", "output", "check"],
)
def test_a_blank_title_output_or_check_is_refused_naming_it(
    amendment: TaskAmendment, part: str
) -> None:
    with pytest.raises(EmptyPartError, match=f"^{part} is empty$"):
        amended_task(TASK, amendment)


def test_a_check_given_to_a_task_that_held_none_is_kept() -> None:
    bare = make_task(ID, "a task", "an output", "", CREATED)
    assert amended_task(bare, TaskAmendment(check="make lint")).check == RedFirst("make lint")


@pytest.mark.parametrize(
    ("task", "error", "line"),
    [
        (BEGUN, StartedAlreadyError, f"T-0001 is started: {STARTED_ALONE}"),
        (
            blocked_task(BEGUN, "no key", "developer", ON),
            BlockedError,
            f"T-0001 is blocked: {BACKLOG_ALONE}",
        ),
        (DONE, CompletedAlreadyError, "T-0001 is completed already"),
        (removed_task(TASK, "not needed", ON), TaskRemovedError, "T-0001 is removed already"),
    ],
    ids=["started", "blocked", "completed", "removed"],
)
def test_a_task_that_is_not_in_backlog_is_refused_with_its_whole_line(
    task: TaskState, error: type[ValueError], line: str
) -> None:
    with pytest.raises(error, match=f"^{line}$"):
        amended_task(task, TaskAmendment(title="another"))


def test_an_amend_of_the_title_of_a_guard_keeps_the_guard() -> None:
    guard = make_task(ID, "a task", "an output", "", CREATED, "make test", guard=True)
    assert amended_task(guard, TaskAmendment(title="another")).check == Guard("make test")


def test_an_amend_giving_a_check_to_a_guard_gives_a_guard() -> None:
    guard = make_task(ID, "a task", "an output", "", CREATED, "make test", guard=True)
    assert amended_task(guard, TaskAmendment(check="make lint")).check == Guard("make lint")


@pytest.mark.parametrize(
    ("task", "expected"),
    [(BEGUN, replace(BEGUN, description="why")), (HELD, replace(HELD, description="why"))],
    ids=["started", "blocked"],
)
def test_the_description_of_a_started_or_blocked_task_is_rewritten(
    task: TaskState, expected: TaskState
) -> None:
    assert amended_task(task, TaskAmendment(description="why")) == expected


@pytest.mark.parametrize("task", [BEGUN, HELD], ids=["started", "blocked"])
def test_a_blank_description_clears_that_of_a_started_or_blocked_task(task: TaskState) -> None:
    assert amended_task(task, TaskAmendment(description=" ")).description == ""


def test_the_output_of_a_started_task_is_rewritten() -> None:
    assert amended_task(BEGUN, TaskAmendment(expected_output="x")) == replace(
        BEGUN, expected_output="x"
    )


def test_a_blank_output_given_to_a_started_task_is_refused() -> None:
    with pytest.raises(EmptyPartError, match="output"):
        amended_task(BEGUN, TaskAmendment(expected_output=" "))


@pytest.mark.parametrize(
    ("task", "line"),
    [(BEGUN, STARTED_ALONE), (HELD, BACKLOG_ALONE)],
    ids=["started", "blocked"],
)
def test_a_check_given_to_a_started_or_blocked_task_is_refused(task: TaskState, line: str) -> None:
    with pytest.raises((StartedAlreadyError, BlockedError), match=line):
        amended_task(task, TaskAmendment(check="make lint"))


def test_an_output_given_to_a_blocked_task_is_refused() -> None:
    with pytest.raises(BlockedError, match=BACKLOG_ALONE):
        amended_task(HELD, TaskAmendment(expected_output="x"))


def test_a_guard_given_to_a_task_in_backlog_makes_its_check_a_guard() -> None:
    task = make_task(ID, "a task", "an output", "", CREATED, "make test")
    assert amended_task(task, TaskAmendment(guard=True)).check == Guard("make test")


def test_the_guard_of_a_started_task_makes_its_check_a_guard_of_the_same_command() -> None:
    begun = started_task(make_task(ID, "a task", "an output", "", CREATED, "make test"), ON)
    amended = amended_task(begun, TaskAmendment(guard=True))
    assert amended == replace(begun, check=Guard("make test"))


def test_the_guard_of_a_started_task_with_no_check_is_refused_in_the_words_of_the_add() -> None:
    bare = started_task(make_task(ID, "a task", "an output", "", CREATED), ON)
    with pytest.raises(GuardError, match=r"^a guard needs its check: --guard is given with"):
        amended_task(bare, TaskAmendment(guard=True))
