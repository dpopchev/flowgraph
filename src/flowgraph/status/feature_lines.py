"""The lines status writes for one Feature, with the work items listed under it.

A block of the Feature, of a work item or of a Task comes first, as the line of it shows.
"""

from collections.abc import Iterable

from flowgraph.feature import FeatureRow
from flowgraph.status.buckets import BACKLOG_BUCKET, COMPLETED_BUCKET, IN_PROGRESS_BUCKET
from flowgraph.status.rows import BACKLOG, COMPLETED
from flowgraph.status.work_item_lines import (
    added_below,
    blocked_line,
    completed_line,
    waiting_line,
    work_item_lines,
)
from flowgraph.story import StoryRow
from flowgraph.upkeep import UpkeepRow
from flowgraph.work_item import BLOCKED


def feature_lines(feature: FeatureRow) -> str:
    """One Feature: its id, its work items completed of all, then its title.

    A Feature of the Backlog reads [n W], n the work items it holds, [] when it holds none; a
    completed one is listed whole, its id, its commit and its title, with no count of its work
    items. Under it each started work item of it, written as one of a bucket is with its Tasks
    being worked, two columns further in. Every work item in Backlog of a Feature in progress is
    listed after those started, in the order of the Feature, on the first line alone of its
    bucket, marked `~` when it waits, with no line `-- depends on` below it; under a Feature in
    another bucket only those that can start are listed, whole. A completed work item of a
    Feature in progress stays listed under it, after those, with no descent to its Tasks. A
    blocked one is marked `!` before its id, with what it waits on and why on a line of its own
    below it, under its id (S-0135). So is one whose work item is blocked or holds a blocked
    Task, with what the first such says, as the line of it does: read from the rows at each
    listing, and kept nowhere. The block of the Feature itself comes first, then that of a work
    item, then that of a Task. A removed one is listed as a removed work item is, its reason on
    a line of its own below it, under its id, without the progress: its work items have no line.
    """
    if feature.reason:
        return f"{added_below(f'  {feature.id}  {feature.title}', feature.reason)}\n"
    progress = _progress(feature)
    commit = f"{feature.commit}  " if feature.commit else ""
    in_progress = feature.bucket == IN_PROGRESS_BUCKET
    queued = (
        row
        for row in feature.work_items
        if (row.state == BACKLOG if in_progress else row.next_to_start)
    )
    started = (
        line
        for row in (*feature.started, *queued)
        for line in _lines(row, in_progress and row.state == BACKLOG)
    )
    done = (
        line
        for row in feature.work_items
        if feature.bucket == IN_PROGRESS_BUCKET and row.state == COMPLETED
        for line in completed_line(row).splitlines()
    )
    under = "".join(f"  {line}\n" for line in (*started, *done))
    line = f"{feature.id}  {progress}{commit}{feature.title}"
    own = (feature.waiting_on, feature.block_reason)
    block = own if feature.waiting_on else _waited_on(feature.started)
    head = blocked_line(line, block) if block[0] else waiting_line(line, feature.waits_for)
    return f"{head}\n{under}"


def _lines(row: StoryRow | UpkeepRow, first_only: bool) -> list[str]:
    """The lines of a work item under its Feature; its first alone when it waits in the Backlog."""
    lines = work_item_lines(row).splitlines()
    return lines[:1] if first_only else lines


def _progress(feature: FeatureRow) -> str:
    """The count before the title: [n W] in the Backlog, n/m W in progress, none when completed."""
    if feature.bucket == BACKLOG_BUCKET:
        return f"[{feature.held} W]  " if feature.held else "[]  "
    if feature.bucket == COMPLETED_BUCKET:
        return ""
    return f"{feature.completed}/{feature.held} W  "


def _waited_on(rows: Iterable[StoryRow | UpkeepRow]) -> tuple[str, str]:
    """What the first block of the work items waits on and why; empty when none is blocked.

    Per work item in the order given, its own block comes first, then that of its first blocked
    Task.
    """
    blocked = (
        block
        for row in rows
        for block in (
            (row.waiting_on, row.block_reason),
            *((task.waiting_on, task.reason) for task in row.tasks if task.state == BLOCKED),
        )
        if block[0]
    )
    return next(blocked, ("", ""))
