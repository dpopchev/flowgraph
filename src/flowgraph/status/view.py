"""The status of a record: its work items and its Features listed by bucket, read from its store.

A view: it reads the rows, the queue and the Features of the record and changes nothing. A
Feature is one item of its bucket, listed in place of its work items: a started one of
InProgress, a completed one of Completed, one never started of the bucket derived from its work
items.
"""

from collections.abc import Collection, Iterable, Mapping
from datetime import UTC, datetime, tzinfo
from pathlib import Path

from flowgraph.feature import FeatureRow
from flowgraph.output_format import OutputFormat
from flowgraph.parent import parse_feature_id
from flowgraph.risk import is_risk_id
from flowgraph.snapshot import Snapshot
from flowgraph.status.board import BOARD, board_text
from flowgraph.status.buckets import (
    BACKLOG_BUCKET,
    COMPLETED_BUCKET,
    IN_PROGRESS_BUCKET,
    REMOVED_BUCKET,
)
from flowgraph.status.document import chosen_format, status_json, status_short_json
from flowgraph.status.frame import frame_head, record_progress
from flowgraph.status.next import NEXT_ONLY, StartLimit, with_start_now
from flowgraph.status.outside import Outside, outside_block
from flowgraph.status.placed import PlacedFeature, placed_features, waiting_features, with_features
from flowgraph.status.risks import open_risks, risk_rows
from flowgraph.status.rows import BACKLOG, COMPLETED, backlog_as_added, rows_by_id
from flowgraph.status.text import cut_lines, status_text
from flowgraph.status.tops import WHOLE, Tops
from flowgraph.status.waits import with_waits
from flowgraph.store.queue import Entry, Inside, Line, Placed, queued
from flowgraph.store.store import Store
from flowgraph.work_item import IN_PROGRESS, STARTED, WorkItemId, WorkItemRow


def _backlog_lines(
    alone: Mapping[WorkItemId, WorkItemRow], features: Iterable[PlacedFeature]
) -> dict[Placed, WorkItemRow | FeatureRow]:
    """The lines of the Backlog under the id of each, in the order added.

    They are the work items standing alone given that are in Backlog, and the Features in
    Backlog. Those added at one time keep the order given, the work items before the Features.
    """
    added: list[tuple[datetime, Placed, WorkItemRow | FeatureRow]] = [
        *((alone[item_id].created, item_id, alone[item_id]) for item_id in backlog_as_added(alone)),
        *(
            (at, parse_feature_id(row.id), row)
            for at, row in features
            if row.bucket == BACKLOG_BUCKET
        ),
    ]
    return {placed: row for _, placed, row in sorted(added, key=lambda each: each[0])}


def find_backlog(store: Store) -> list[Entry]:
    """The Backlog of the record as its queue places it, read anew.

    Its lines in the order added, then the work items in Backlog under a Feature in the order
    added, each inside its Feature: the Feature may have left the Backlog.
    """
    rows = rows_by_id(store)
    features = placed_features(store, rows.values())
    alone = {item_id: row for item_id, row in rows.items() if not row.parent}
    under = {item_id: row for item_id, row in rows.items() if row.parent}
    inside = [
        Inside(item_id, parse_feature_id(under[item_id].parent))
        for item_id in backlog_as_added(under)
    ]
    return [*(Line(placed) for placed in _backlog_lines(alone, features)), *inside]


def _completed_risks(store: Store, risks: bool) -> list[WorkItemRow]:
    """The completed Risks, each listed by Completed as any other row; none unless risks is set.

    A Risk holds no Task, so no Feature waits on one and none is a row of a Feature.
    """
    return [row for row in risk_rows(store) if row.state == COMPLETED] if risks else []


def _started_risks(store: Store, risks: bool) -> list[WorkItemRow]:
    """The started and blocked Risks, listed by InProgress as any other row; none unless risks."""
    return [row for row in risk_rows(store) if row.state in IN_PROGRESS] if risks else []


def status_rows(
    store: Store, limit: StartLimit = NEXT_ONLY, risks: bool = False
) -> list[WorkItemRow | FeatureRow]:
    """The work items standing alone and the Features of the record, in the order of the buckets.

    The plain data every format of status writes, each fact set on its row: what an item waits
    for, the next to start, the block of a Feature. A Feature is listed in its bucket in place of
    its work items: those in Backlog and the completed ones are on no line, the started ones
    under its own. The Backlog lists the work items and the Features placed in its queue, then
    the others as they were added; InProgress the last started first and Completed the last
    completed first, a Feature by its last work item to reach it, a completed one by its own
    completed time; Removed the last removed first, a work item of a Feature that is not removed
    too, a removed Feature among them by its removed time, those of one time by kind and
    number. A removed Feature is listed in place of its work items as any other:
    they are on no line: removed with it or before, or completed. A work item under a Feature
    the record does not hold, as a file edited by hand names, is listed as one standing alone,
    since no line of a Feature lists it. With risks, a removed Risk is listed in Removed as any
    other row, after the work items of its time, and a completed one in Completed by its
    completed time; an open one is on no row, see risk_rows.
    """
    rows = with_waits(rows_by_id(store))
    features = waiting_features(placed_features(store, rows.values()), rows, store)
    held = {row.id for _, row in features}
    alone = {item_id: row for item_id, row in rows.items() if row.parent not in held}
    backlog = _backlog_lines(alone, features)
    in_queue = queued(store.load_queue(), backlog)
    started = [
        row for row in [*alone.values(), *_started_risks(store, risks)] if row.state in IN_PROGRESS
    ]
    completed = [
        row for row in [*alone.values(), *_completed_risks(store, risks)] if row.state == COMPLETED
    ]
    with_them = {row.id for _, row in features if row.bucket == REMOVED_BUCKET}
    removed = [
        row
        for row in [*rows.values(), *(risk_rows(store) if risks else [])]
        if row.state not in (BACKLOG, *IN_PROGRESS, COMPLETED) and row.parent not in with_them
    ]
    counted = [*rows.values(), *_started_risks(store, risks)]
    taken = sum(row.state in IN_PROGRESS for row in counted)
    started_count = sum(row.state == STARTED for row in counted)
    listed = [
        *(backlog[placed] for placed in in_queue),
        *with_features(started, features, IN_PROGRESS_BUCKET, last_first=True),
        *with_features(completed, features, COMPLETED_BUCKET, last_first=True),
        *with_features(removed, features, REMOVED_BUCKET, last_first=True),
    ]
    return with_start_now(listed, limit, taken, started_count)


def _outside_block(outside: Outside | None, tops: Tops) -> str:
    """The block of the outside items under their top; none without a snapshot."""
    return "" if outside is None else outside_block(outside.snapshot, tops.outside, outside.at)


def status_item(
    store: Store,
    tops: Tops = WHOLE,
    limit: StartLimit = NEXT_ONLY,
    limited: bool = False,
    outside: Outside | None = None,
) -> str:
    """The text of the work items standing alone and of the Features of the record, by bucket.

    Under a top, each heading having its own, it lists that many, the first ones; the rows are
    those of `status_rows` under the limit. With limited, In Progress is headed with the started
    work items against limits.started: status and watch ask for it, context does not. With
    outside, the block of the outside items in progress of its snapshot stands after In Progress;
    context gives none.
    """
    most = limit.started_most if limited else None
    rows = status_rows(store, limit, risks=True)
    return status_text(
        rows,
        tops,
        inbox=store.find_inbox(),
        started_most=most,
        risks=open_risks(store),
        outside=_outside_block(outside, tops),
    )


def watch_item(
    store: Store,
    tops: Tops,
    limit: StartLimit,
    buckets: Collection[str],
    at: datetime,
    record: Path,
    board: bool = False,
    width: int | None = None,
    zone: tzinfo = UTC,
    snapshot: Snapshot | None = None,
) -> str:
    """The text of a frame of watch: its head, then the items of the buckets named.

    A frame is its own: the progress of the record, the time of the frame and the record it
    reads, then the buckets the configuration names, which status does not (S-0105, S-0136,
    S-0201). The progress counts the whole record whatever the buckets shown; the rows are read
    once. With board the text is the columns of the board on that width, not the list; the
    buckets named do not choose its columns, and it lists no outside item. The time of the head is
    shown in the zone. The block of the snapshot, if any, is aged to the time of the frame.
    """
    rows = status_rows(store, limit, risks=True)
    inbox, risks = store.find_inbox(), open_risks(store)
    text = (
        board_text(rows, tops, width, limit.started_most, inbox, risks)
        if board
        else status_text(
            rows,
            tops,
            buckets,
            inbox=inbox,
            started_most=limit.started_most,
            risks=risks,
            outside=_outside_block(Outside(snapshot, at), tops),
        )
    )
    held = [row for row in rows if not is_risk_id(row.id)]
    return frame_head(record_progress(held), at, record, zone) + text


def status_output(
    store: Store,
    tops: Tops,
    format_: str,
    width: int | None,
    limit: StartLimit,
    short: bool = False,
    outside: Outside | None = None,
) -> str:
    """The status of the record in the format asked for: text cut to the width, or the document.

    The document lists every item, whatever the tops, and is never cut to the width; with short
    it lists the top of each bucket and no Tasks, and the text is the same either way. The format
    board is the text as columns (S-0218), cut to the width as it is built. Raises
    StatusFormatError when the format is none of them; the record is not read then.
    """
    if format_ == BOARD:
        return board_text(
            status_rows(store, limit, risks=True),
            tops,
            width,
            limit.started_most,
            store.find_inbox(),
            open_risks(store),
        )
    if chosen_format(format_) == OutputFormat.JSON:
        rows, risks = status_rows(store, limit, risks=True), open_risks(store)
        held = None if outside is None else outside.snapshot
        return (
            status_short_json(rows, tops, risks, held) if short else status_json(rows, risks, held)
        )
    return cut_lines(status_item(store, tops, limit, limited=True, outside=outside), width)
