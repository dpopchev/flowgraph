"""The text fgraph writes for the record: its items by bucket.

The text of one item whole is in flowgraph.status.show.
"""

from collections.abc import Collection, Iterable, Sequence
from typing import assert_never

from flowgraph.feature import FeatureRow
from flowgraph.status.buckets import (
    APART,
    BACKLOG_BUCKET,
    BUCKETS,
    IN_PROGRESS_BUCKET,
    is_listed_in,
)
from flowgraph.status.feature_lines import feature_lines
from flowgraph.status.headed import Limited, headed, started_count
from flowgraph.status.next import start_now_ids
from flowgraph.status.review import review_ids
from flowgraph.status.risks import risks_text
from flowgraph.status.tops import WHOLE, Tops, top_of
from flowgraph.status.work_item_lines import work_item_lines
from flowgraph.work_item import WorkItemRow

# What ends a line cut to the width of the terminal.
CUT = "..."


def status_text(
    rows: Iterable[WorkItemRow | FeatureRow],
    tops: Tops = WHOLE,
    buckets: Collection[str] | None = None,
    inbox: Sequence[str] = (),
    started_most: int | None = None,
    risks: Sequence[WorkItemRow] = (),
    outside: str = "",
) -> str:
    """The items by bucket, in the order of the flow: a heading word with its count, then its items.

    The heading of a bucket is its word, Backlog, In Progress, Completed or Removed, see heading.
    The notes of the inbox, when there are any, open the text under Inbox (n), one name a line,
    the first ones up to tops.inbox, then `... N more`. The open Risks, when there are any, are
    the block Risks (n) above the Backlog, as filed, the first ones up to tops.risks, then
    `... N more`; the buckets named in `buckets` do not hold them.

    A completed item is listed with its commit when it holds one, a removed one with its reason.
    Removed stands apart from the flow: its heading is listed only when an item is removed. A
    Feature is one item of its bucket, listed among the work items in the order given. Under a
    top, each heading having its own, it lists that many of its items, the first ones given,
    then how many more it holds; its count stays that of all of them. A line that can
    start that the top leaves out is listed after it in InProgress; in the Backlog it is counted
    in the lines `... N more`, `M can start` and `next ID`, and not listed; M counts the items of
    the Backlog that can start within development.parallel less the work items started, every
    one when parallel is left out, and ID is the first of them. Only the buckets named in
    `buckets` are listed, heading and items; none lists every bucket. Under started_most, the
    limit of limits.started, In Progress is headed with the started work items against it.
    The text `outside`, the block of the outside items in progress, stands after the items of In
    Progress and is no part of its count; with In Progress left out of `buckets` it is too.
    """
    listed = list(rows)
    limited = None if started_most is None else Limited(started_count(listed), started_most)
    lines: list[str] = []
    if inbox:
        lines.append(f"Inbox ({len(inbox)})\n")
        lines.extend(_top_of([f"  {name}\n" for name in inbox], tops.inbox))
    lines.append(risks_text(risks, tops.risks))
    for bucket, states in BUCKETS:
        if buckets is not None and bucket not in buckets:
            continue
        in_bucket = [row for row in listed if is_listed_in(row, bucket, states)]
        held = [_item_lines(row) for row in in_bucket]
        if bucket == APART and not held:
            continue
        pinned = [
            at for at, row in enumerate(in_bucket) if start_now_ids([row]) or review_ids([row])
        ]
        lines.append(f"{headed(bucket, len(held), limited)}\n")
        top = top_of(tops, bucket)
        if bucket == BACKLOG_BUCKET:
            lines.extend(_top_of_backlog(held, top, start_now_ids(in_bucket)))
        else:
            lines.extend(_top_of(held, top, pinned))
        if bucket == IN_PROGRESS_BUCKET:
            lines.append(outside)
    return "".join(lines)


def cut_lines(text: str, width: int | None) -> str:
    """The text with each line longer than the width cut to it, ending with `...`.

    Without a width every line is whole. A width under that of the mark leaves the mark alone.
    """
    if width is None:
        return text
    keep = max(width - len(CUT), 0)
    lines = (line if len(line) <= width else f"{line[:keep]}{CUT}" for line in text.splitlines())
    return "".join(f"{line}\n" for line in lines)


def _item_lines(row: WorkItemRow | FeatureRow) -> str:
    """One item of a bucket in the lines it is written in: a work item, or a Feature."""
    match row:
        case FeatureRow():
            return feature_lines(row)
        case WorkItemRow():
            return work_item_lines(row)
        case _ as unreachable:
            assert_never(unreachable)


def _top_of_backlog(items: Sequence[str], top: int | None, able: Sequence[str]) -> list[str]:
    """The first items up to the top, then how many more there are, and how many can start.

    The ids in able are the items of the Backlog that can start within development.parallel
    less the work items started, every one when parallel is left out, in their order; the first
    of them is named on a line of its own after the count of those that can start; with none
    able to start, only the count of the more is written.
    """
    if top is None or len(items) <= top:
        return list(items)
    more = f"  ... {len(items) - top} more\n"
    if not able:
        return [*items[:top], more]
    return [*items[:top], more, f"  {len(able)} can start\n", f"  next {able[0]}\n"]


def _top_of(items: Sequence[str], top: int | None, pinned: Collection[int] = ()) -> list[str]:
    """The first items up to the top, then how many more there are; every item without a top.

    An item is counted once, whatever the lines it is written in: a work item with its Tasks
    being worked, a Feature with its started work items. Each pinned item, by its place, is
    listed after the top in its order when the top leaves it out, and is not one of those more.
    """
    if top is None or len(items) <= top:
        return list(items)
    shown = list(items[:top])
    left_out = [at for at in sorted(pinned) if at >= top]
    shown.extend(items[at] for at in left_out)
    more = len(items) - top - len(left_out)
    return [*shown, f"  ... {more} more\n"] if more else shown
