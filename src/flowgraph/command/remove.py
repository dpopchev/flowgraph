"""The removal of a Feature, beside that of a work item and of a Task: `fgraph remove` takes all.

A Feature is to its work items what a work item is to its Tasks: one in Backlog, started or
blocked is removed with its reason, and its work items in Backlog are removed with it, for the
same reason, as a removed work item keeps its Tasks; a completed one stays. A Task of a started
work item is removed alone, from its work item. Nothing is deleted. It runs on the store of a
record, as the commands of a work item do (`flowgraph.item.commands`).
"""

from datetime import datetime
from typing import assert_never

from flowgraph.across.relation_depends import superseded_by_asked
from flowgraph.across.term_remove import remove_term_item
from flowgraph.feature import Feature, removed_feature
from flowgraph.item.commands import MESSAGE, Written, remove_item
from flowgraph.item.happened import FeatureRemoved
from flowgraph.item.id import id_spelled, parse_moved_id
from flowgraph.item.moves import load_holder
from flowgraph.parent import FeatureId, feature_id_text
from flowgraph.record import Now
from flowgraph.relation import RelationError
from flowgraph.risk import RISK, is_risk_id
from flowgraph.status import rows_under
from flowgraph.store.store import Store
from flowgraph.task import (
    TaskId,
    completed_already,
    is_blocked,
    started_already,
    task_id_text,
)
from flowgraph.term import is_term_name
from flowgraph.work_item import (
    BlockedWorkItem,
    CompletedWorkItem,
    RemovedWorkItem,
    StartedWorkItem,
    WorkItem,
    WorkItemId,
    WorkItemState,
    parse_work_item_id,
    remove_task,
    removed_work_item,
    work_item_id_text,
)


def _removed_with(
    feature: str, item: WorkItemState, reason: str, on: datetime, begun: bool
) -> RemovedWorkItem | None:
    """The work item of the Feature of that name removed with it; None for one left as it is.

    One removed before stays as it was, with the reason it had; under a Feature begun, started
    or blocked, a completed one stays too. Raises StartedAlreadyError, BlockedError or
    CompletedAlreadyError naming the Feature and the work item that is started, blocked, or
    completed under one in Backlog.
    """
    named = work_item_id_text(item.id)
    match item:
        case WorkItem():
            return removed_work_item(item, reason, on)
        case RemovedWorkItem():
            return None
        case StartedWorkItem():
            raise started_already(named, f"{feature} cannot be removed: ")
        case BlockedWorkItem():
            raise is_blocked(named, f"{feature} cannot be removed: ")
        case CompletedWorkItem() if begun:
            return None
        case CompletedWorkItem():
            raise completed_already(named, f"{feature} cannot be removed: ")
        case _ as unreachable:
            assert_never(unreachable)


def removed_under(
    feature: FeatureId, reason: str, on: datetime, begun: bool, store: Store
) -> list[RemovedWorkItem]:
    """The work items of the Feature removed with it, in the order of the record.

    One left as it is, by `_removed_with`, is not among them; its refusals are raised. A Risk
    under the Feature is one of them, read apart since rows_under lists the four kinds alone. A
    Risk is closed from Backlog, so a completed one stays under a Feature in Backlog as well.
    """
    named = feature_id_text(feature)
    risks = [
        parse_work_item_id(RISK, row.id)
        for row in store.find_work_item_rows(RISK)
        if row.parent == named
    ]
    gone = [
        _removed_with(named, store.load_work_item(held), reason, on, begun)
        for held in rows_under(feature, store)
    ]
    gone += [_removed_with(named, store.load_work_item(held), reason, on, True) for held in risks]
    return [item for item in gone if item is not None]


def _remove_task(task_id: TaskId, reason: str, store: Store, now: Now) -> Written:
    """Remove the Task of that id from its started work item for the reason; what it says."""
    holder = remove_task(
        task_id=task_id,
        reason=reason,
        load_holder=load_holder(store),
        save_work_item=store.save_work_item,
        now=now,
    )
    moved = f"{task_id_text(task_id)} of {work_item_id_text(holder)}"
    return Written(f"removed {moved}\n", MESSAGE.format(f"remove {moved}"))


def remove_any_item(
    item: str,
    reason: str | None,
    store: Store,
    now: Now,
    superseded_by: str | None = None,
    about: tuple[str, ...] = (),
    governs: tuple[str, ...] = (),
) -> Written:
    """Remove the term of that name, or the Feature, work item or Task of that id, for the reason.

    Returns what the write says. A work item may name the one that supersedes it in place of the
    reason or beside it; a Feature, a Task and a term, which is removed by `remove_term_item`,
    take the reason alone. A work item removed with its reason and terms or files keeps the
    reason too as a decision line (`remove_item`); a term, a Task and a Feature refuse them. A
    Task of a started work item is removed from it, in Backlog, started or blocked. A Feature is
    removed with every work item of it in Backlog, each for the same reason, as one write; one
    removed before stays as it was, and under a started or blocked Feature a completed one does
    too. The Feature is saved first and alone, so a save of it refused, as on the branch of a
    work item, leaves nothing written; its work items in Backlog are removed by `react` of
    flowgraph.command.react after it, in the same write, a refused save of one putting every
    file back.
    Raises ItemIdError naming every kind when the text is the id of none, TaskIdError or
    FeatureIdError for an id below 1, FeatureNotFoundError when the record holds no such
    Feature, EmptyPartError when the reason is blank, CompletedAlreadyError or
    RemovedAlreadyError when the Feature is completed or removed, and StartedAlreadyError when a
    work item of it is started, or CompletedAlreadyError when one is completed under a Feature
    in Backlog; for a Task the refusal of `remove_task`, for a work item that of `remove_item`
    or of `superseded_by_asked`. RelationError when neither is given, when a Feature or a Task
    is given what supersedes it, when terms or files are given with no reason and when a term,
    a Task or a Feature is given them. Nothing is saved.
    """
    if reason is None and superseded_by is None:
        raise RelationError("a remove takes --reason or --superseded-by, or both")
    if (about or governs) and reason is None:
        raise RelationError("--about and --governs keep the reason: they take --reason")
    line_asked = bool(about or governs)
    if is_term_name(item) and id_spelled(item) == item:
        if line_asked:
            raise RelationError(f"{item} is a term: it is removed with --reason alone")
        if superseded_by is not None:
            raise RelationError(f"{item} is a term: it is removed with --reason alone")
        return remove_term_item(item, reason or "", store)
    if is_risk_id(item):
        if superseded_by is not None:
            raise RelationError(f"{item} is a Risk: it is removed with --reason alone")
        return remove_item(item, reason or "", store, now, None, about, governs)
    match parse_moved_id(item):
        case WorkItemId():
            superseding = superseded_by_asked(superseded_by, item, store)
            return remove_item(item, reason or "", store, now, superseding, about, governs)
        case TaskId() | FeatureId() if line_asked:
            raise RelationError(f"{item} takes no --about and no --governs: its reason is no line")
        case TaskId() as task_id if superseded_by is not None:
            named = task_id_text(task_id)
            raise RelationError(f"{named} is a Task: it is removed with --reason alone")
        case TaskId() as task_id:
            return _remove_task(task_id, reason or "", store, now)
        case FeatureId() if superseded_by is not None:
            raise RelationError(f"{item} is a Feature: it is removed with --reason alone")
        case FeatureId() as feature_id:
            return _remove_feature(feature_id, reason or "", store, now)
        case _ as unreachable:
            assert_never(unreachable)


def _remove_feature(feature_id: FeatureId, reason: str, store: Store, now: Now) -> Written:
    """Remove the Feature of that id with its work items in Backlog for the reason; what it says."""
    named = feature_id_text(feature_id)
    on = now()
    loaded = store.features.load_feature(feature_id)
    removed = removed_feature(loaded, reason, on)
    begun = not isinstance(loaded, Feature)
    removed_under(feature_id, reason, on, begun, store)
    store.features.save_feature(removed)
    happened = (FeatureRemoved(feature_id, reason, on, begun),)
    return Written(f"removed {named}\n", MESSAGE.format(f"remove {named}"), happened=happened)
