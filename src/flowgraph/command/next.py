"""The next work item of a started Feature: the completion of the one before starts it.

A Feature is to its work items what a work item is to its Tasks: it starts them in turn. The
completion of a work item under a started Feature starts the first of its work items in Backlog
in the order of the queue, beside those of it still started, in the same write, as `fgraph
start` of that work item would. A next work item that cannot start leaves the completion as it
is, and the completion says why: a blocked Feature starts none, and neither does a next work
item with no complexity while an agent drives the development. reacted of flowgraph.command.react
runs the start after the completion. It runs on the store of a record, as the commands of a
work item do (`flowgraph.item.commands`).
"""

from typing import assert_never

from flowgraph.across.relation_depends import StartWaitsError, check_start_waits
from flowgraph.command.start import check_start_under_feature, first_in_backlog
from flowgraph.development.driver import NoComplexityError, check_complexity
from flowgraph.development.limits import LimitError, check_started_limit
from flowgraph.development.parallel import ParallelError, check_parallel
from flowgraph.development.scope import OutOfScopeError
from flowgraph.feature import (
    BlockedFeature,
    CompletedFeature,
    Feature,
    RemovedFeature,
    StartedFeature,
)
from flowgraph.item.commands import Written
from flowgraph.item.moves import start_item
from flowgraph.parent import FeatureId, Standalone
from flowgraph.record import Config, Now
from flowgraph.store.store import Store
from flowgraph.task import BlockedError, NoTaskError
from flowgraph.work_item import WorkItemId, work_item_id_text
from flowgraph.work_item.slug import SlugError

# What leaves the next work item in Backlog: each refusal of its start, the completion standing.
NOT_STARTED = (
    NoTaskError,
    NoComplexityError,
    ParallelError,
    LimitError,
    BlockedError,
    StartWaitsError,
    OutOfScopeError,
    SlugError,
)


def next_of(item_id: WorkItemId, store: Store) -> WorkItemId | None:
    """The work item the completion of that one starts; None when it starts none.

    It is the first work item in Backlog of the started Feature the work item is under: of a
    blocked one too, whose block then refuses its start. A work item standing alone starts
    none, and neither does one under a Feature never started, removed, or completed, with that
    completion or before it.
    """
    match store.load_work_item(item_id).parent:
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
            return first_in_backlog(feature_id, store)
        case _ as unreachable:
            assert_never(unreachable)


def start_next(item_id: WorkItemId, store: Store, now: Now, config: Config) -> Written:
    """Start the work item in Backlog of that id, as `fgraph start` of it does; what it says.

    Raises one of NOT_STARTED when its Feature is blocked, when it depends on a work item not
    completed, when as many are started as the configuration starts at once, when it has no
    Task, when it holds no complexity and an agent drives the development, when its title gives
    no slug or when the branch written on writes another work item alone; nothing is saved.
    """
    named = work_item_id_text(item_id)
    check_start_under_feature(named, store)
    check_start_waits(named, store)
    check_parallel(named, store.find_work_item_rows, config)
    check_started_limit(named, store.find_work_item_rows, config)
    check_complexity(named, store.load_work_item, config)
    return start_item(named, None, store, now)
