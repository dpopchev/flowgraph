"""The state of a work item or a Task as the record writes it, and the commit it holds."""

from typing import Final, assert_never

from flowgraph.criterion import evidence_text
from flowgraph.task import (
    BlockedTask,
    CompletedTask,
    Move,
    RemovedTask,
    StartedTask,
    StateName,
    Task,
    TaskState,
    refused,
)
from flowgraph.work_item.id import work_item_id_text
from flowgraph.work_item.model import (
    BlockedWorkItem,
    CompletedWorkItem,
    RemovedAlreadyError,
    RemovedWorkItem,
    StartedWorkItem,
    WorkItem,
    WorkItemState,
)

# The state of a started work item or Task, as the record writes it: its one name.
STARTED: Final = StateName.STARTED

# The state of a blocked work item or Task, as the record writes it.
BLOCKED: Final = StateName.BLOCKED

# The states listed under InProgress: a started work item and a blocked one.
IN_PROGRESS = frozenset({STARTED, BLOCKED})


def state_name(item: WorkItemState | TaskState) -> StateName:
    """The state of a work item or a Task as the record writes it."""
    match item:
        case WorkItem() | Task():
            return StateName.BACKLOG
        case StartedWorkItem() | StartedTask():
            return StateName.STARTED
        case BlockedWorkItem() | BlockedTask():
            return StateName.BLOCKED
        case CompletedWorkItem() | CompletedTask():
            return StateName.COMPLETED
        case RemovedWorkItem() | RemovedTask():
            return StateName.REMOVED
        case _ as unreachable:
            assert_never(unreachable)


def commit_sha(item: WorkItemState | TaskState) -> str:
    """The sha of the commit of a completed work item or Task; empty for one that has none."""
    match item:
        case CompletedWorkItem() | CompletedTask():
            return evidence_text(item.commit)
        case WorkItem() | StartedWorkItem() | BlockedWorkItem() | RemovedWorkItem():
            return ""
        case Task() | StartedTask() | BlockedTask() | RemovedTask():
            return ""
        case _ as unreachable:
            assert_never(unreachable)


def work_item_refusal(move: Move, item: WorkItemState) -> Exception:
    """The refusal of the move of the work item in its state, in the words every command prints."""
    return refused(move, state_name(item), work_item_id_text(item.id), RemovedAlreadyError(item.id))
