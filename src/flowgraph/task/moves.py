"""The moves of a Task between its states: started, blocked and unblocked, then completed or
removed."""

from datetime import datetime
from typing import assert_never

from flowgraph.criterion import Evidence, said
from flowgraph.task.id import task_id_text
from flowgraph.task.model import (
    BlockedTask,
    CompletedTask,
    RemovedTask,
    StartedAlreadyError,
    StartedTask,
    Task,
    TaskRemovedError,
    TaskState,
    task_state_name,
)
from flowgraph.task.refusal import Move, completed_already, in_backlog, refused, unblock_first


def _refusal(move: Move, task: TaskState) -> Exception:
    """The refusal of the move of the Task in its state, in the words every command prints."""
    named = task_id_text(task.id)
    return refused(
        move, task_state_name(task), named, TaskRemovedError(f"{named} is removed already")
    )


def started(task: TaskState, on: datetime) -> StartedTask:
    """The Task started on that time.

    Raises StartedAlreadyError when it is started, BlockedError when it is blocked,
    CompletedAlreadyError when it is completed and TaskRemovedError when it is removed.
    """
    match task:
        case Task():
            return StartedTask(
                task.id,
                task.title,
                task.expected_output,
                task.description,
                task.created,
                on.replace(microsecond=0),
                check=task.check,
            )
        case StartedTask():
            raise StartedAlreadyError(f"{task_id_text(task.id)} is started already")
        case BlockedTask():
            raise unblock_first(task_id_text(task.id))
        case CompletedTask():
            raise completed_already(task_id_text(task.id))
        case RemovedTask():
            raise TaskRemovedError(f"{task_id_text(task.id)} is removed already")
        case _ as unreachable:
            assert_never(unreachable)


def blocked(task: TaskState, reason: str, waiting_on: str, on: datetime) -> BlockedTask:
    """The started Task blocked on that time, kept to the second, for the reason given.

    Raises NotStartedError when it is in Backlog, BlockedError when it is blocked already,
    CompletedAlreadyError when it is completed, TaskRemovedError when it is removed and
    EmptyPartError when the reason or what it waits on is blank.
    """
    match task:
        case StartedTask():
            return BlockedTask(
                task.id,
                task.title,
                task.expected_output,
                task.description,
                task.created,
                task.started,
                said("reason", reason),
                on.replace(microsecond=0),
                said("waiting on", waiting_on),
                task.check,
            )
        case Task() | BlockedTask() | CompletedTask() | RemovedTask():
            raise _refusal("block", task)
        case _ as unreachable:
            assert_never(unreachable)


def unblocked(task: TaskState) -> StartedTask:
    """The blocked Task started again, with the started time it had; its block is dropped.

    Raises NotBlockedError when it is in Backlog, started, completed or removed.
    """
    match task:
        case BlockedTask():
            return StartedTask(
                task.id,
                task.title,
                task.expected_output,
                task.description,
                task.created,
                task.started,
                task.check,
            )
        case Task() | StartedTask() | CompletedTask() | RemovedTask():
            raise _refusal("unblock", task)
        case _ as unreachable:
            assert_never(unreachable)


def removed(task: TaskState, reason: str, on: datetime) -> RemovedTask:
    """The Task removed on that time, kept to the second, for the reason given.

    One in Backlog, started or blocked is removed alike: its started time and its block are
    dropped. Raises CompletedAlreadyError when it is completed, TaskRemovedError when it is
    removed already and EmptyPartError when the reason is blank.
    """
    match task:
        case Task() | StartedTask() | BlockedTask():
            return RemovedTask(
                task.id,
                task.title,
                task.expected_output,
                task.description,
                task.created,
                on.replace(microsecond=0),
                said("reason", reason),
                task.check,
            )
        case CompletedTask():
            raise completed_already(task_id_text(task.id))
        case RemovedTask():
            raise TaskRemovedError(f"{task_id_text(task.id)} is removed already")
        case _ as unreachable:
            assert_never(unreachable)


def completed(task: TaskState, on: datetime, commit: Evidence) -> CompletedTask:
    """The Task completed on that time in that commit, or without one.

    Raises NotStartedError when it is in Backlog, BlockedError when it is blocked,
    CompletedAlreadyError when it is completed and TaskRemovedError when it is removed.
    """
    match task:
        case Task():
            raise in_backlog(task_id_text(task.id))
        case StartedTask():
            return CompletedTask(
                task.id,
                task.title,
                task.expected_output,
                task.description,
                task.created,
                task.started,
                on.replace(microsecond=0),
                commit,
                task.check,
            )
        case BlockedTask():
            raise unblock_first(task_id_text(task.id))
        case CompletedTask():
            raise completed_already(task_id_text(task.id))
        case RemovedTask():
            raise TaskRemovedError(f"{task_id_text(task.id)} is removed already")
        case _ as unreachable:
            assert_never(unreachable)
