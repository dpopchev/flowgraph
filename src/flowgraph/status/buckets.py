"""The buckets of the flow: their names, the states of the items listed in each, and the apart one.

A bucket lists a row by its state, a Feature by the bucket of its own row.
"""

from collections.abc import Collection, Sequence
from typing import Final, assert_never

from flowgraph.feature import FeatureRow
from flowgraph.record.listing import Bucket, WatchShows
from flowgraph.task import StateName
from flowgraph.work_item import WorkItemRow

BACKLOG_BUCKET: Final = Bucket.BACKLOG.value
IN_PROGRESS_BUCKET: Final = Bucket.IN_PROGRESS.value
COMPLETED_BUCKET: Final = Bucket.COMPLETED.value
REMOVED_BUCKET: Final = Bucket.REMOVED.value

# The buckets of the flow in their order, each with the states of an item shown in it.
BUCKETS: Sequence[tuple[str, Collection[str]]] = (
    (BACKLOG_BUCKET, frozenset({StateName.BACKLOG})),
    (IN_PROGRESS_BUCKET, frozenset({StateName.STARTED, StateName.BLOCKED})),
    (COMPLETED_BUCKET, frozenset({StateName.COMPLETED})),
    (REMOVED_BUCKET, frozenset({StateName.REMOVED})),
)

# The bucket that stands apart from the flow: listed by status only when it holds an item.
APART = REMOVED_BUCKET

# The words that head each bucket in every listing; the names above stay in the JSON and the config.
HEADINGS = {
    BACKLOG_BUCKET: "Backlog",
    IN_PROGRESS_BUCKET: "In Progress",
    COMPLETED_BUCKET: "Completed",
    REMOVED_BUCKET: "Removed",
}


def heading(bucket: str) -> str:
    """The word that heads a bucket in a listing; a name that is no bucket raises KeyError."""
    return HEADINGS[bucket]


def is_listed_in(row: WorkItemRow | FeatureRow, bucket: str, states: Collection[str]) -> bool:
    """True when the bucket of those states lists the row: a Feature by the bucket of its row."""
    match row:
        case FeatureRow():
            return row.bucket == bucket
        case WorkItemRow():
            return row.state in states
        case _ as unreachable:
            assert_never(unreachable)


def shown_buckets(shows: WatchShows) -> frozenset[str]:
    """The names of the buckets a configuration shows."""
    return frozenset(shows.buckets)
