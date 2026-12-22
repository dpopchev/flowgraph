"""The lines that can start now: the next to start alone, or as many as the development allows.

Plain data read from the work items of the started Features and the lines of the Backlog in
the order of its queue, kept in one place for every view that lists it. It follows
`flowgraph.status.waits`, which sets what each line waits for. The limit is a sum type mapped
from the configuration here, since `flowgraph.development` imports this package and may not
be imported by it. With the development driven by an agent, a work item is planned only once
it holds a complexity beside its Task, a Feature's first work item alone needing a Task; the
limit carries the driver.
"""

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, replace
from typing import assert_never

from flowgraph.feature import FeatureRow
from flowgraph.record import Config, Parallel, Unlimited
from flowgraph.record.layers import UNLIMITED, Development, Driver, Limit
from flowgraph.status.buckets import BACKLOG_BUCKET
from flowgraph.status.held_starts import Place, free_places, start_item
from flowgraph.work_item import WorkItemRow

type Line = WorkItemRow | FeatureRow

# The state of a row in Backlog, as the record writes it.
BACKLOG = "backlog"


@dataclass(frozen=True)
class NextOnly:
    """The development is off: the next to start is the one line."""

    started_most: int | None = None  # the most limits.started allows started; None for none
    shared: tuple[str, ...] = ()  # development.shared_paths: the files two started items may share


@dataclass(frozen=True)
class Within:
    """At most that many work items are started at once, those started counted."""

    most: int
    driver: Driver = Driver.DEVELOPER
    started_most: int | None = None  # the most limits.started allows started; None for none
    shared: tuple[str, ...] = ()  # development.shared_paths: the files two started items may share


@dataclass(frozen=True)
class NoLimit:
    """The development is on and limits nothing: every line that waits for nothing can start."""

    driver: Driver = Driver.DEVELOPER
    started_most: int | None = None  # the most limits.started allows started; None for none
    shared: tuple[str, ...] = ()  # development.shared_paths: the files two started items may share


# How many lines can start now.
type StartLimit = NextOnly | Within | NoLimit

# The one value of the next to start alone, the default of a view.
NEXT_ONLY = NextOnly()


def start_limit(development: Development, started: Limit = UNLIMITED) -> StartLimit:
    """The limit the development sets on the lines that can start, carrying limits.started too."""
    started_most = started.most if isinstance(started, Parallel) else None
    shared = development.shared_paths
    if not development.enabled:
        return NextOnly(started_most, shared=shared)
    match development.parallel:
        case Unlimited():
            return NoLimit(development.driver, started_most, shared)
        case Parallel(most):
            return Within(most, development.driver, started_most, shared)
        case _ as unreachable:
            assert_never(unreachable)


def start_limit_of(config: Config) -> StartLimit:
    """The limit the configuration sets on the lines that can start: its development and limits."""
    return start_limit(config.development, config.limits.started)


def _can_start(line: Line) -> bool:
    """True when the start of the line takes it: it waits for nothing and has a work item to start.

    A Feature starts its first work item in Backlog, so one holding none cannot start.
    """
    match line:
        case FeatureRow():
            return line.held > 0 and not line.waits_for
        case WorkItemRow():
            return not line.waits_for
        case _ as unreachable:
            assert_never(unreachable)


def _in_backlog(row: Line) -> bool:
    """True when the row is a line of the Backlog."""
    match row:
        case FeatureRow():
            return row.bucket == BACKLOG_BUCKET
        case WorkItemRow():
            return row.state == BACKLOG
        case _ as unreachable:
            assert_never(unreachable)


def _asked(item: WorkItemRow, driver: Driver) -> bool:
    """True when the work item holds what the driver asks: nothing of a developer, a complexity."""
    match driver:
        case Driver.DEVELOPER:
            return True
        case Driver.AGENT:
            return bool(item.complexity)
        case _ as unreachable:
            assert_never(unreachable)


def _planned(line: Line, driver: Driver) -> bool:
    """True when the line is planned: a work item holds a Task and what the driver asks.

    A Feature's first work item in Backlog, in the start order its work items are held in, holds
    a Task; each one in Backlog holds what the driver asks.
    """
    match line:
        case WorkItemRow():
            return bool(line.tasks) and _asked(line, driver)
        case FeatureRow():
            in_backlog = [item for item in line.work_items if item.state == BACKLOG]
            return all(_asked(item, driver) for item in in_backlog) and all(
                item.tasks for item in in_backlog[:1]
            )
        case _ as unreachable:
            assert_never(unreachable)


def _startable_under(row: Line, driver: Driver) -> list[int]:
    """The places, in the order held, of the work items of a started Feature that can start.

    One in Backlog that waits for nothing and holds a Task and what the driver asks. A Feature
    not started, a blocked one included, and a work item standing alone give none.
    """
    match row:
        case FeatureRow(is_started=True):
            return [
                at
                for at, item in enumerate(row.work_items)
                if item.state == BACKLOG
                and not item.waits_for
                and item.tasks
                and _asked(item, driver)
            ]
        case FeatureRow() | WorkItemRow():
            return []
        case _ as unreachable:
            assert_never(unreachable)


def _with_places(at: int, row: Line, places: Collection[Place]) -> Line:
    """The row with its own can-start flag and those of its work items set by the places taken."""
    match row:
        case FeatureRow():
            items = [
                replace(item, next_to_start=(at, under) in places)
                for under, item in enumerate(row.work_items)
            ]
            return replace(row, work_items=items, next_to_start=(at, None) in places)
        case WorkItemRow():
            return replace(row, next_to_start=(at, None) in places)
        case _ as unreachable:
            assert_never(unreachable)


def _room(limit: StartLimit, started: int, started_count: int) -> int | None:
    """The places the limits leave, the smaller of the two; None for none.

    The development counts the work items in progress, a blocked one too; limits.started counts
    those started alone.
    """
    parallel = max(limit.most - started, 0) if isinstance(limit, Within) else None
    most = limit.started_most
    started_room = None if most is None else max(most - started_count, 0)
    return min((room for room in (parallel, started_room) if room is not None), default=None)


def _candidates(rows: Sequence[Line], limit: StartLimit) -> list[tuple[Place, WorkItemRow | None]]:
    """The places a start would take, in the order held, each with the work item it starts.

    Off the development, the lines of the Backlog that wait for nothing; on, the work items of the
    started Features first, then the planned lines of the Backlog that wait for nothing.
    """
    if isinstance(limit, NextOnly):
        lines = [(at, row) for at, row in enumerate(rows) if _in_backlog(row) and _can_start(row)]
        return [((at, None), start_item(row)) for at, row in lines]
    driver = limit.driver
    under = [
        ((at, at_item), row.work_items[at_item])
        for at, row in enumerate(rows)
        if isinstance(row, FeatureRow)
        for at_item in _startable_under(row, driver)
    ]
    lines = [
        ((at, None), start_item(row))
        for at, row in enumerate(rows)
        if _in_backlog(row) and _can_start(row) and _planned(row, driver)
    ]
    return [*under, *lines]


def with_start_now(
    rows: Sequence[Line], limit: StartLimit, started: int, started_count: int = 0
) -> list[Line]:
    """The rows in their order, each place that can start now flagged, under the room left.

    A place is taken when no file of its work item is named by a started or blocked work item,
    the places taken before it counting as started, as fgraph start refuses them (B-0132): the
    overlap check of flowgraph.work_item.overlap. The first places taken are the work items in
    Backlog of the started Features, then the lines of the Backlog in their order; a line that
    waits or is not planned is skipped. Off, the first line of the Backlog that can start is
    flagged alone, and none when the room is 0.
    """
    free = free_places(rows, _candidates(rows, limit), limit.shared)
    room = _room(limit, started, started_count)
    most = (1 if room is None else min(room, 1)) if isinstance(limit, NextOnly) else room
    places = free[:most]
    return [_with_places(at, row, places) for at, row in enumerate(rows)]


def _own_ids(row: Line) -> list[str]:
    """The ids of the work items that can start under the row, the Feature's own flag apart."""
    match row:
        case FeatureRow():
            return [item.id for item in row.work_items if item.next_to_start]
        case WorkItemRow():
            return []
        case _ as unreachable:
            assert_never(unreachable)


def start_now_ids(rows: Iterable[Line]) -> list[str]:
    """The ids of the places that can start now, in the order they take them.

    The work items under the started Features first, then the lines of the Backlog.
    """
    listed = list(rows)
    return [
        *(id_ for row in listed for id_ in _own_ids(row)),
        *(row.id for row in listed if row.next_to_start),
    ]
