"""The heading of a bucket: its word and its count, and for In Progress under a limit the started."""

from collections.abc import Iterable
from dataclasses import dataclass

from flowgraph.feature import FeatureRow
from flowgraph.status.buckets import IN_PROGRESS_BUCKET, heading
from flowgraph.work_item import STARTED, WorkItemRow


@dataclass(frozen=True)
class Limited:
    """The work items started against the most limits.started allows."""

    started: int
    most: int


def started_count(rows: Iterable[WorkItemRow | FeatureRow]) -> int:
    """The work items in the state started among the rows and under their Features.

    A blocked one is not counted, as the refusal of a start does not count it.
    """
    count = 0
    for row in rows:
        under = row.started if isinstance(row, FeatureRow) else [row]
        count += sum(1 for item in under if item.state == STARTED)
    return count


def headed(bucket: str, count: int, limited: Limited | None) -> str:
    """The heading of the bucket: In Progress under a limit, `In Progress (2/3)`, else its count."""
    if bucket == IN_PROGRESS_BUCKET and limited is not None:
        return f"{heading(bucket)} ({limited.started}/{limited.most})"
    return f"{heading(bucket)} ({count})"
