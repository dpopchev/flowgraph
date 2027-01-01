"""The tracker keys of the configuration: each dotted name with how it reads the tracker table.

Split from `flowgraph.across.record_setting`, which lists them among every key.
"""

from collections.abc import Callable

from flowgraph.record.config_key import (
    TRACKER_APPROVER,
    TRACKER_AREA,
    TRACKER_BUCKETS,
    TRACKER_ITERATION,
    TRACKER_KINDS,
    TRACKER_NAME,
    TRACKER_ORGANIZATION,
    TRACKER_PROJECT,
    TRACKER_RESOLUTION_TEXT,
    TRACKER_TAG_BLOCKED,
    TRACKER_TAG_NEW,
    TRACKER_TEAM,
    TRACKER_TOKEN_FILE,
    tracker_state,
    tracker_state_also,
    tracker_tag,
    tracker_type,
)
from flowgraph.record.tracker import Tracker

# The value a tracker holds under a key, None when it holds none.
Held = Callable[[Tracker], str | None]

# Every tracker key in the order it is listed, with how it reads the tracker.
TRACKER_SETTINGS: tuple[tuple[str, Held], ...] = (
    (TRACKER_NAME, lambda tracker: None if tracker.name is None else tracker.name.value),
    (TRACKER_APPROVER, lambda tracker: tracker.approver.value),
    *((tracker_type(kind), lambda t, kind=kind: t.types.get(kind)) for kind in TRACKER_KINDS),
    *(
        (tracker_state(bucket), lambda t, bucket=bucket: t.states.get(bucket))
        for bucket in TRACKER_BUCKETS
    ),
    *(
        (
            tracker_state_also(bucket),
            lambda t, bucket=bucket: ", ".join(t.states_also.get(bucket, ())) or None,
        )
        for bucket in TRACKER_BUCKETS
    ),
    *((tracker_tag(kind), lambda t, kind=kind: t.tags.get(kind)) for kind in TRACKER_KINDS),
    (TRACKER_TAG_BLOCKED, lambda tracker: tracker.tag_blocked),
    (TRACKER_TAG_NEW, lambda tracker: tracker.tag_new),
    (TRACKER_AREA, lambda tracker: tracker.area),
    (TRACKER_ITERATION, lambda tracker: tracker.iteration),
    (TRACKER_ORGANIZATION, lambda tracker: tracker.organization),
    (TRACKER_PROJECT, lambda tracker: tracker.project),
    (TRACKER_TOKEN_FILE, lambda tracker: tracker.token_file),
    (TRACKER_RESOLUTION_TEXT, lambda tracker: tracker.resolution_text.value),
    (TRACKER_TEAM, lambda tracker: tracker.team),
)
