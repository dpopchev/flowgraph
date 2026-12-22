"""The JSON document of status: the buckets with every item of them, and the next to start.

The short document, `status_short_json`, is the same cut for a reader with a bound: each bucket
lists its first items under its top, no work item holds its Tasks, and what fgraph status
--format json --short prints is that document.

A second formatter of the rows `flowgraph.status.view` lists, beside the text: no fact is
computed here. The document holds `buckets`, each with its `name`, its `count` and every one of
its `items`, in the order of the flow and of the rows given, and `next_to_start`, the id of the
line that can start first, or null. A work item holds its `id`, `kind`, `title`, `state`, `commit`,
`answer` (a completed Risk's, else null), `reason` and `superseded_by` (null while empty),
`progress` (its Tasks `completed` of `total`, counting no removed Task), its `tasks` and the ids
it `waits_for`. A work item holds its `complexity` too, the word or null, and its `agent`, the
name or null. A work item holds its `block` as well -- the `reason` and what it is `waiting_on`
while it is blocked, or null; its `reason` stays that of a removal. A work item holds its `flow`
too: null for a row that holds none, else its `lead_seconds`, `cycle_seconds` (whole seconds)
and `held_share` as the row holds it; the times of an item in progress run to the clock, so two
runs print the same bytes at one time of the clock. A Feature holds no flow of its own. A Task
holds its `id`, `title`, `state`, `commit`, `reason` and `waiting_on`; its `reason` while it is
blocked or once it is removed. A Feature holds its `id`, `kind`, `title`, `commit`, `reason`,
`progress` (its work items `completed` of `total`), the ids its first work item `waits_for`, its
`block` -- the `reason` and what it is `waiting_on`, or null -- and its `work_items`: every work
item under it, in any state, shaped as a work item of a bucket, in the order `fgraph show` of
the Feature lists them. `can_start` lists the ids of every line that can start now, in
order, and `next_to_start` is the first of them. `ready_for_review` lists the ids of the work
items marked `@` in the text, in the order it lists them. `risks` lists the open Risks, whole and in
the order filed, each shaped as a work item of a bucket and none of them in a bucket, a count or
`can_start`; it is `[]` with none. `outside` is null with no snapshot of the last pull, else
its `seen_at` time, its `count` and its `items`, each the `name`, `type`, `state`, `title` and
`changed_by` of an outside item in progress; the short document lists the first of them as
its top says.
"""

import json
from collections.abc import Iterable
from typing import Any, assert_never

from flowgraph.feature import FeatureRow
from flowgraph.snapshot import Snapshot
from flowgraph.status.buckets import BUCKETS, is_listed_in
from flowgraph.status.next import start_now_ids
from flowgraph.status.outside import outside_json
from flowgraph.status.review import counted, review_ids
from flowgraph.status.tops import Tops, top_of
from flowgraph.store.store import HELD_KINDS
from flowgraph.task import TaskRow
from flowgraph.work_item import FlowTimes, WorkItemRow
from flowgraph.work_kind import WorkKind

# The two formats of status; the first is the default.
TEXT = "text"
JSON = "json"

# The state of a completed Task, as the record writes it.
_COMPLETED = "completed"

type Row = WorkItemRow | FeatureRow
type Item = dict[str, Any]


class StatusFormatError(ValueError):
    """A format of status that is none there is."""


def chosen_format(format_: str) -> str:
    """The format of status asked for.

    Raises StatusFormatError naming the word and the two formats when it is neither.
    """
    if format_ not in (TEXT, JSON):
        raise StatusFormatError(
            f"--format {format_!r} is not {TEXT} or {JSON}, the two formats of status"
        )
    return format_


def status_json(
    rows: Iterable[Row], risks: Iterable[WorkItemRow] = (), outside: Snapshot | None = None
) -> str:
    """The document of the rows given: every bucket with its count and every item, as JSON.

    The keys are sorted and the text ends with a newline, so two runs on one record print the
    same bytes.
    """
    return _document(list(rows), None, list(risks), outside)


def status_short_json(
    rows: Iterable[Row],
    tops: Tops,
    risks: Iterable[WorkItemRow] = (),
    outside: Snapshot | None = None,
) -> str:
    """The short document of the rows: each bucket cut to its top, no work item holding its Tasks.

    A bucket lists its first items, as many as its top says (every one for None) and counts all
    of them; `can_start`, `next_to_start` and `ready_for_review` are read over every row.
    """
    return _document(list(rows), tops, list(risks), outside)


def _document(
    listed: list[Row], tops: Tops | None, risks: list[WorkItemRow], outside: Snapshot | None
) -> str:
    """The document of the rows; cut to those tops without Tasks when given, whole when None."""
    buckets = [
        {
            "name": bucket,
            "count": len(items),
            "items": [_item(row, short=tops is not None) for row in _first(items, bucket, tops)],
        }
        for bucket, states in BUCKETS
        for items in [[row for row in listed if is_listed_in(row, bucket, states)]]
    ]
    can_start = start_now_ids(listed)
    document = {
        "buckets": buckets,
        "can_start": can_start,
        "next_to_start": can_start[0] if can_start else None,
        "ready_for_review": review_ids(listed),
        "risks": [_work_item(row, short=tops is not None) for row in risks],
        "outside": outside_json(outside, None if tops is None else tops.outside),
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def _first(items: list[Row], bucket: str, tops: Tops | None) -> list[Row]:
    """The items of a bucket under its top; every one when there are no tops or the top is None."""
    top = None if tops is None else top_of(tops, bucket)
    return items if top is None else items[:top]


def _item(row: Row, *, short: bool = False) -> Item:
    """One item of a bucket: a work item, or a Feature."""
    match row:
        case FeatureRow():
            return _feature(row, short)
        case WorkItemRow():
            return _work_item(row, short)
        case _ as unreachable:
            assert_never(unreachable)


def _work_item(row: WorkItemRow, short: bool = False) -> Item:
    """A work item with its Tasks, none when short; its kind is that of the prefix of its id.

    Its block is held while it waits on someone.
    """
    kinds = {kind.prefix: kind.noun.lower() for kind in HELD_KINDS}
    block = {"reason": row.block_reason, "waiting_on": row.waiting_on} if row.waiting_on else None
    item = {
        "agent": row.agent or None,
        "block": block,
        "id": row.id,
        "kind": kinds[row.id.partition("-")[0]],
        "complexity": row.complexity or None,
        "title": row.title,
        "state": row.state,
        "commit": row.commit or None,
        "answer": row.answer or None,
        "reason": row.reason or None,
        "superseded_by": row.superseded_by or None,
        "progress": {
            "completed": sum(task.state == _COMPLETED for task in counted(row)),
            "total": len(counted(row)),
        },
        "tasks": [_task(task) for task in row.tasks],
        "waits_for": list(row.waits_for),
        "flow": _flow(row.flow),
    }
    if short:
        del item["tasks"]
    return item


def _flow(flow: FlowTimes | None) -> Item | None:
    """The times of a work item in whole seconds and its held share, or none."""
    if flow is None:
        return None
    return {
        "lead_seconds": int(flow.lead.total_seconds()),
        "cycle_seconds": int(flow.cycle.total_seconds()),
        "held_share": flow.held_share,
    }


def _task(task: TaskRow) -> Item:
    """A Task with its state, and its reason and what it waits on while it is blocked."""
    return {
        "id": task.id,
        "title": task.title,
        "state": task.state,
        "commit": task.commit or None,
        "reason": task.reason or None,
        "waiting_on": task.waiting_on or None,
    }


def _feature(row: FeatureRow, short: bool = False) -> Item:
    """A Feature with every work item under it; its block when it waits on someone."""
    block = {"reason": row.block_reason, "waiting_on": row.waiting_on} if row.waiting_on else None
    return {
        "id": row.id,
        "kind": WorkKind.FEATURE.value,
        "title": row.title,
        "commit": row.commit or None,
        "reason": row.reason or None,
        "progress": {"completed": row.completed, "total": row.held},
        "waits_for": list(row.waits_for),
        "block": block,
        "work_items": [_work_item(each, short) for each in row.work_items],
    }
