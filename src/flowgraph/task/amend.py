"""The amend of a Task, part by part: it is no move, the Task stays in its state.

A Task in Backlog takes every part; a started one takes its description, its output and the guard
mark, its title and its check command being amended in Backlog alone; a blocked one takes its
description alone.
"""

from dataclasses import dataclass, replace
from enum import StrEnum
from typing import assert_never

from flowgraph.criterion import said
from flowgraph.task.check import check_command, is_guard, make_check
from flowgraph.task.id import task_id_text
from flowgraph.task.model import (
    BlockedTask,
    CompletedTask,
    RemovedTask,
    StartedAlreadyError,
    StartedTask,
    Task,
    TaskState,
    make_task,
)
from flowgraph.task.refusal import completed_already, is_blocked, task_removed

ALONE = "its title, its output and its check are amended in Backlog alone"
STARTED_ALONE = "its title and its check are amended in Backlog alone"


class TaskPart(StrEnum):
    """The parts of a Task an amend names: each the word of its option, and of the field of an
    amend that states it, in the order the parts are listed."""

    TITLE = "title"
    DESCRIPTION = "description"
    OUTPUT = "output"
    CHECK = "check"
    GUARD = "guard"


@dataclass(frozen=True)
class TaskAmendment:
    """The parts of a Task to rewrite, each None where it stays as it was."""

    title: str | None = None
    expected_output: str | None = None
    check: str | None = None
    description: str | None = None
    guard: bool | None = None


def _given[T](part: T | None, was: T) -> T:
    """The part given, or the one the Task had."""
    return was if part is None else part


def _description(amendment: TaskAmendment, was: str) -> str:
    """The description given, or the one the Task had; a blank one clears it."""
    description = _given(amendment.description, was)
    return description if description.strip() else ""


def _backlog_alone(amendment: TaskAmendment) -> bool:
    """True when the amendment names a part that only a Task in Backlog takes."""
    parts = (amendment.title, amendment.expected_output, amendment.check, amendment.guard)
    return any(part is not None for part in parts)


def amended_task(task: TaskState, amendment: TaskAmendment) -> Task | StartedTask | BlockedTask:
    """The Task rebuilt in its own state with the parts given, each other part as it was.

    A blank description clears it. A started Task takes its description, its output and the guard
    mark, its check command kept, a blocked one its description alone. Raises
    EmptyPartError when a title, an output or a check given is blank, GuardError when a guard is
    given to a Task with no check, StartedAlreadyError when a
    started Task is given another part, BlockedError when a blocked one is, CompletedAlreadyError
    when it is completed and TaskRemovedError when it is removed.
    """
    named = task_id_text(task.id)
    match task:
        case Task():
            return make_task(
                task.id,
                _given(amendment.title, task.title),
                _given(amendment.expected_output, task.expected_output),
                _description(amendment, task.description),
                task.created,
                _given(amendment.check, check_command(task.check)),
                is_guard(task.check) if amendment.guard is None else amendment.guard,
            )
        case StartedTask():
            if _backlog_alone(replace(amendment, expected_output=None, guard=None)):
                raise StartedAlreadyError(f"{named} is started: {STARTED_ALONE}")
            guard = _given(amendment.guard, is_guard(task.check))
            return replace(
                task,
                expected_output=said(
                    "output", _given(amendment.expected_output, task.expected_output)
                ),
                description=_description(amendment, task.description),
                check=make_check(check_command(task.check), guard),
            )
        case BlockedTask():
            if _backlog_alone(amendment):
                raise is_blocked(named, rest=f": {ALONE}")
            return replace(task, description=_description(amendment, task.description))
        case CompletedTask():
            raise completed_already(named)
        case RemovedTask():
            raise task_removed(named)
        case _ as unreachable:
            assert_never(unreachable)
