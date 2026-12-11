"""What a frame of `fgraph watch` adds to what `fgraph status` lists: progress and time.

The progress of the record and the time of the frame (S-0105, narrowed by the developer on
2026-11-23), computed from the rows status lists and from a time given to it; it reads no store
and no clock.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, tzinfo
from pathlib import Path
from typing import assert_never

from flowgraph.feature import FeatureRow
from flowgraph.feature.views import REMOVED
from flowgraph.status.rows import COMPLETED
from flowgraph.work_item import WorkItemRow


@dataclass(frozen=True)
class Progress:
    """The work items of a record completed, and the work items it holds."""

    completed: int
    held: int


def record_progress(rows: Iterable[WorkItemRow | FeatureRow]) -> Progress:
    """The work items completed of those held, over the rows status lists.

    A work item under a Feature is on no row of its own but for a removed one, which adds
    nothing, so none is counted twice; a Feature adds the count it holds itself.
    """
    completed = held = 0
    for row in rows:
        match row:
            case FeatureRow():
                completed += row.completed
                held += row.held
            case WorkItemRow():
                held += row.state != REMOVED
                completed += row.state == COMPLETED
            case unreachable:
                assert_never(unreachable)
    return Progress(completed, held)


def frame_head(progress: Progress, at: datetime, record: Path, zone: tzinfo = UTC) -> str:
    """The head of a frame: the progress as `N/M W` and the time, then the record it reads.

    The time is shown in the zone, with its offset (S-0277).
    """
    stamp = at.astimezone(zone).isoformat(sep=" ", timespec="seconds")
    return f"{progress.completed}/{progress.held} W  {stamp}\nrecord: {record}\n"
