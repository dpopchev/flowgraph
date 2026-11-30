"""The amend of a Task, part by part: it is no move, the Task stays in its state.

A Task in Backlog takes every part; a started or blocked one takes its description alone, its
title, its output and its check being amended in Backlog alone.
"""

from dataclasses import dataclass, replace
from typing import assert_never

from flowgraph.task.check import check_command, is_guard
from flowgraph.task.id import task_id_text
from flowgraph.task.model import (
    BlockedError,
    BlockedTask,
    CompletedAlreadyError,
    CompletedTask,
    RemovedTask,
    StartedAlreadyError,
    StartedTask,
    Task,
    TaskRemovedError,
    TaskState,
    make_task,
)

ALONE = "its title, its output and its check are amended in Backlog alone"


@dataclass(frozen=True)
class TaskAmendment:
    """The parts of a Task to rewrite, each None where it stays as it was."""

    title: str | None = None
    expected_output: str | None = None
    check: str | None = None
    description: str | None = None


def _given[T](part: T | None, was: T) -> T:
    """The part given, or the one the Task had."""
    return was if part is None else part


def _description(amendment: TaskAmendment, was: str) -> str:
    """The description given, or the one the Task had; a blank one clears it."""
    description = _given(amendment.description, was)
    return description if description.strip() else ""


def _backlog_alone(amendment: TaskAmendment) -> bool:
    """True when the amendment names a part that only a Task in Backlog takes."""
    parts = (amendment.title, amendment.expected_output, amendment.check)
    return any(part is not None for part in parts)


def amended(task: TaskState, amendment: TaskAmendment) -> Task | StartedTask | BlockedTask:
    """The Task rebuilt in its own state with the parts given, each other part as it was.

    A blank description clears it. A started or blocked Task takes its description alone. Raises
    EmptyPartError when a title, an output or a check given is blank, StartedAlreadyError when a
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
                is_guard(task.check),
            )
        case StartedTask():
            if _backlog_alone(amendment):
                raise StartedAlreadyError(f"{named} is started: {ALONE}")
            return replace(task, description=_description(amendment, task.description))
        case BlockedTask():
            if _backlog_alone(amendment):
                raise BlockedError(f"{named} is blocked: {ALONE}")
            return replace(task, description=_description(amendment, task.description))
        case CompletedTask():
            raise CompletedAlreadyError(f"{named} is completed already")
        case RemovedTask():
            raise TaskRemovedError(f"{named} is removed already")
        case _ as unreachable:
            assert_never(unreachable)
