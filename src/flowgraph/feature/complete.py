"""The completion of a Feature: it completes with its last work item, in the same write.

A Feature is to its work items what a work item is to its Tasks: a started Feature is completed
by the completion that leaves each work item of it completed or removed, at the time and in the
commit of that completion. Only a completion completes it: the removal of its last work item in
Backlog leaves it started. It runs on the store of a record, as the commands of a work item do
(`flowgraph.item.commands`).
"""

from typing import assert_never

from flowgraph.feature import (
    DONE,
    BlockedFeature,
    CompletedFeature,
    Feature,
    RemovedFeature,
    StartedFeature,
    completed_feature,
)
from flowgraph.parent import FeatureId, Standalone
from flowgraph.record.store import Store
from flowgraph.status import rows_under
from flowgraph.work_item import CompletedWorkItem


def completed_with(done: CompletedWorkItem, store: Store) -> CompletedFeature | None:
    """The Feature the completion of the work item completes, completed; None when it does none.

    It is the started Feature the work item is under, blocked or not, once each other work item
    of it is completed or removed, at the completed time and in the commit of the work item. A
    work item standing alone completes none, and neither does one under a Feature never
    started, whose bucket stays derived, or under one completed or removed already. reacted of
    flowgraph.command.react runs it on each completion and saves the Feature it returns. Raises
    FeatureNotFoundError when the record holds no Feature of the id the work item names.
    """
    match done.parent:
        case Standalone():
            return None
        case FeatureId() as feature_id:
            feature = store.features.load_feature(feature_id)
        case _ as unreachable:
            assert_never(unreachable)
    match feature:
        case Feature() | CompletedFeature() | RemovedFeature():
            return None
        case StartedFeature() | BlockedFeature():
            under = rows_under(feature_id, store)
            others = [row for item_id, row in under.items() if item_id != done.id]
            if all(row.state in DONE for row in others):
                return completed_feature(feature, done.completed, done.commit)
            return None
        case _ as unreachable:
            assert_never(unreachable)
