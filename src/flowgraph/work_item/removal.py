"""The removal of a work item: it drops out of Backlog or of InProgress with its reason.

Removed stands apart from the flow: nothing is deleted, and a removed work item takes no move.
One in Backlog is kept whole; a started or a blocked one keeps its completed Tasks, and its other
Tasks are removed with it (S-0148).
"""

from collections.abc import Iterable
from datetime import datetime
from typing import assert_never

from flowgraph.criterion import said
from flowgraph.knowledge import KnowledgeLine
from flowgraph.relation import RelationError
from flowgraph.task import (
    BlockedTask,
    CompletedTask,
    Move,
    RemovedTask,
    StartedTask,
    Task,
    TaskState,
    removed_task,
)
from flowgraph.work_item.id import (
    NO_SUCCESSOR,
    NoSuccessor,
    Successor,
    WorkItemId,
    work_item_id_text,
)
from flowgraph.work_item.model import (
    BlockedWorkItem,
    CompletedWorkItem,
    OpenWorkItem,
    RemovedWorkItem,
    StartedWorkItem,
    WorkItem,
    WorkItemState,
)
from flowgraph.work_item.state import work_item_refusal


def _reason_kept(reason: str, superseded_by: WorkItemId | None) -> str:
    """The reason as kept: it says something, unless a work item supersedes the removed one."""
    return said("reason", reason) if superseded_by is None else reason.strip()


def _superseded_by_kept(item: WorkItemId, superseded_by: WorkItemId | None) -> Successor:
    """The work item that supersedes the item, NO_SUCCESSOR for none; raises RelationError when
    it is the item itself."""
    if superseded_by == item:
        raise RelationError(f"{work_item_id_text(item)} cannot be superseded by itself")
    return NO_SUCCESSOR if superseded_by is None else superseded_by


def _removed_with(
    tasks: Iterable[TaskState], why: str, on: datetime
) -> tuple[CompletedTask | RemovedTask, ...]:
    """The Tasks of a started work item removed: each completed or removed one as it is, every
    other one removed on that time for that reason."""
    kept: list[CompletedTask | RemovedTask] = []
    for task in tasks:
        match task:
            case CompletedTask() | RemovedTask():
                kept.append(task)
            case Task() | StartedTask() | BlockedTask():
                kept.append(removed_task(task, why, on))
            case _ as unreachable:
                assert_never(unreachable)
    return tuple(kept)


def _why(reason: str, by: Successor) -> str:
    """The reason the open Tasks go for: that of the work item, else what supersedes it."""
    if reason:
        return reason
    match by:
        case WorkItemId():
            return f"superseded by {work_item_id_text(by)}"
        case NoSuccessor():
            return reason
        case _ as unreachable:
            assert_never(unreachable)


def _gone(
    item: OpenWorkItem,
    reason: str,
    on: datetime,
    superseded_by: WorkItemId | None,
    line: KnowledgeLine | None,
) -> RemovedWorkItem:
    """The open work item removed, its reason and what supersedes it checked before its Tasks.

    The line, when given, is kept after the knowledge of the item.
    """
    kept = _reason_kept(reason, superseded_by)
    by = _superseded_by_kept(item.id, superseded_by)
    match item:
        case WorkItem():
            tasks: tuple[Task | CompletedTask | RemovedTask, ...] = item.tasks
        case StartedWorkItem() | BlockedWorkItem():
            tasks = _removed_with(item.tasks, _why(kept, by), on)
        case _ as unreachable:
            assert_never(unreachable)
    return RemovedWorkItem(
        item.id,
        item.title,
        item.criterion,
        item.description,
        item.created,
        on.replace(microsecond=0),
        kept,
        tasks,
        item.parent,
        item.complexity,
        item.knowledge if line is None else (*item.knowledge, line),
        item.relations,
        by,
        item.about,
        realizes=item.realizes,
        progress=item.progress,
        external_name=item.external_name,
    )


def removed_work_item(
    item: WorkItemState,
    reason: str,
    on: datetime,
    superseded_by: WorkItemId | None = None,
    line: KnowledgeLine | None = None,
) -> RemovedWorkItem:
    """The work item in Backlog or InProgress removed on that time, kept to the second.

    One in Backlog keeps its Tasks as written. A started or a blocked one loses its started
    time, its agent and its block; its completed Tasks and those removed before are kept, and
    each other Task is removed at that time for its reason, or as superseded by the work item
    named when the reason is blank. It may name the work item that supersedes it, and its reason
    may then be blank. The reason and what supersedes it are checked before any Task is moved.
    The line given, the reason kept as a decision, is appended after the knowledge it had.
    Raises EmptyPartError when the reason is blank with none named, CompletedAlreadyError when
    it is completed, RemovedAlreadyError when it is removed and RelationError when it names
    itself.
    """
    match item:
        case WorkItem() | StartedWorkItem() | BlockedWorkItem():
            return _gone(item, reason, on, superseded_by, line)
        case CompletedWorkItem() | RemovedWorkItem():
            raise work_item_refusal(Move.REMOVE, item)
        case _ as unreachable:
            assert_never(unreachable)


def reason_of(item: WorkItemState) -> str:
    """The reason a removed work item was removed for; empty for one that is not removed."""
    match item:
        case RemovedWorkItem():
            return item.reason
        case WorkItem() | StartedWorkItem() | BlockedWorkItem() | CompletedWorkItem():
            return ""
        case _ as unreachable:
            assert_never(unreachable)


def superseded_by_of(item: WorkItemState) -> str:
    """The id of the work item that supersedes a removed one as written; empty for none."""
    match item:
        case RemovedWorkItem():
            match item.superseded_by:
                case WorkItemId() as named:
                    return work_item_id_text(named)
                case NoSuccessor():
                    return ""
                case _ as unreachable:
                    assert_never(unreachable)
        case WorkItem() | StartedWorkItem() | BlockedWorkItem() | CompletedWorkItem():
            return ""
        case _ as unreachable:
            assert_never(unreachable)
