"""The /goal line of a Feature, read from the record: the shell of the goal."""

from collections.abc import Sequence

from flowgraph.command.start import check_planned
from flowgraph.goal.model import (
    check_driven_by_agent,
    check_scope,
    goal_line,
    make_hours,
)
from flowgraph.parent import FeatureId, FeatureIdError, feature_id_text, parse_feature_id
from flowgraph.record.layers import Development, Limit
from flowgraph.status import backlog_as_added, rows_under
from flowgraph.store.queue import queued
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemId


def goal_output(
    features: Sequence[str], hours: str, store: Store, development: Development, started: Limit
) -> str:
    """The /goal line of the Features for the work items each holds in Backlog, and its newline.

    `started` is limits.started, which the line names beside development.parallel.

    The work items of a Feature are taken in the order it starts them, the Features in the order
    named. Raises GoalDriverError when the development is off or driven by a developer,
    GoalHoursError for hours that are no whole number of 1 or more, FeatureIdError for an id
    that is none or named twice, FeatureNotFoundError for a Feature that is none, and
    EmptyGoalError when one holds no work item in Backlog; it raises NoTaskError or
    NoComplexityError, in the words of the start of the Feature, when its first work item in
    Backlog holds no Task or a work item of it holds no complexity, the first in start order
    named; nothing is written.
    """
    check_driven_by_agent(development)
    bound = make_hours(hours)
    ids = [parse_feature_id(each) for each in features]
    _check_named_once(ids)
    held = [(feature_id, _items_of(feature_id, store)) for feature_id in ids]
    return goal_line(held, development.parallel, bound, started) + "\n"


def _check_named_once(ids: Sequence[FeatureId]) -> None:
    """Check that no Feature is named twice; raises FeatureIdError naming the first repeat."""
    seen: set[FeatureId] = set()
    for each in ids:
        if each in seen:
            raise FeatureIdError(f"{feature_id_text(each)} is named twice: name each Feature once")
        seen.add(each)


def _items_of(feature_id: FeatureId, store: Store) -> list[WorkItemId]:
    """The work items of the Feature in Backlog in start order, once checked planned.

    Tasks on the first alone, a complexity on every one.
    """
    store.features.load_feature(feature_id)
    in_backlog = backlog_as_added(rows_under(feature_id, store))
    start_order = queued(store.load_queue(), in_backlog)
    items = sorted(in_backlog, key=start_order.index)
    check_scope(feature_id, items)
    check_planned(feature_id, store, complexity=True)
    return items
