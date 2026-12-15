"""The limits of work in progress a start or a hand is refused past: `[limits]` of the config.

`limits.started` is the most work items in the state started at once, of every kind, a blocked
one not counted, read with the development on or off. `limits.agent` is the most work items in
progress, started or blocked, one agent holds. The start of a Feature starts one work item, so it
is refused as the start of that one is. A key left out limits nothing and reads no row.
"""

from collections.abc import Iterable
from typing import assert_never

from flowgraph.item.commands import BACKLOG, ItemIdError, parse_item_id
from flowgraph.parent import FeatureId, feature_id_text
from flowgraph.record import Config, Parallel
from flowgraph.record.layers import Limit, Unlimited
from flowgraph.record.limits import LIMITS_AGENT, LIMITS_STARTED
from flowgraph.store.store import HELD_KINDS, FindKindRows
from flowgraph.task import TaskId
from flowgraph.work_item import IN_PROGRESS, STARTED, WorkItemId, WorkItemRow, work_item_id_text


class LimitError(Exception):
    """A work item started or handed past a limit of the configuration; names each it holds."""


def _most(limit: Limit) -> int | None:
    """The most the limit allows; None when it limits nothing."""
    match limit:
        case Unlimited():
            return None
        case Parallel(most):
            return most
        case _ as unreachable:
            assert_never(unreachable)


def _all_rows(find_work_item_rows: FindKindRows) -> list[WorkItemRow]:
    """The rows of every kind, by kind and then by number."""
    return [row for kind in HELD_KINDS for row in find_work_item_rows(kind)]


def _check_started_room(named: str, rows: Iterable[WorkItemRow], most: int) -> None:
    """Check that fewer than that many of the rows are started; a blocked one is not counted.

    Raises LimitError naming what starts one more, the key, its number and every started one.
    """
    started = [row.id for row in rows if row.state == STARTED]
    if len(started) < most:
        return
    limit = f"{LIMITS_STARTED} = {most}"
    raise LimitError(f"{named} cannot start: {limit}, started already: {', '.join(started)}")


def check_started_limit(item: str, find_work_item_rows: FindKindRows, config: Config) -> None:
    """Check that the start of the item of that id leaves no more started than limits.started.

    Raises LimitError naming the key, its number and every started work item when as many are
    started already. A Task is neither counted nor limited. A text that is no id, the id of a
    Feature, whose start checks it, and a work item that is not in Backlog are left to the start.
    The rows are read only with the key set.
    """
    most = _most(config.limits.started)
    if most is None:
        return
    try:
        item_id = parse_item_id(item, HELD_KINDS)
    except ItemIdError:
        return
    match item_id:
        case TaskId():
            return
        case WorkItemId():
            named = work_item_id_text(item_id)
            rows = _all_rows(find_work_item_rows)
            if any(row.id == named and row.state == BACKLOG for row in rows):
                _check_started_room(named, rows, most)
        case _ as unreachable:
            assert_never(unreachable)


def check_feature_started_limit(
    feature: FeatureId, find_work_item_rows: FindKindRows, config: Config
) -> None:
    """Check that the start of the Feature, which starts one work item, leaves no more started.

    It is asked once the Feature is known to start. Raises LimitError naming the Feature, the
    key, its number and every started work item when as many are started already. The rows are
    read only with the key set.
    """
    most = _most(config.limits.started)
    if most is not None:
        _check_started_room(feature_id_text(feature), _all_rows(find_work_item_rows), most)


def check_agent_limit(
    named: str, agent: str | None, find_work_item_rows: FindKindRows, config: Config
) -> None:
    """Check that the agent holds no more work items in progress than limits.agent allows.

    The work item named is not counted, a blocked one is. Raises LimitError naming the work item,
    the agent, the key, its number and every work item the agent holds when it holds as many
    already. No agent passes. The rows are read only with the key set and an agent named.
    """
    most = _most(config.limits.agent)
    if most is None or agent is None:
        return
    held = [
        row.id
        for row in _all_rows(find_work_item_rows)
        if row.state in IN_PROGRESS and row.agent == agent and row.id != named
    ]
    if len(held) < most:
        return
    limit = f"{LIMITS_AGENT} = {most}"
    raise LimitError(
        f"{named} cannot be handed to {agent}: {limit}, held already: {', '.join(held)}"
    )
