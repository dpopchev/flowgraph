"""The keys of free text, which refuse the value none: none is how a key that is not set is shown.

A key that holds none as one of its own words, and a key that takes a closed set of words, a
number or a boolean, are not here: they keep the refusal they have.
"""

from flowgraph.record.archive import ARCHIVE_BOARD
from flowgraph.record.config_key import (
    ABOUT_EXCLUDE,
    ABOUT_REGIONS,
    DELIVERY_INSTALL,
    DEVELOPMENT_GATE,
    DEVELOPMENT_LINT,
    DEVELOPMENT_SHARED_PATHS,
    DEVELOPMENT_TEST_PATHS,
    TRACKER_AREA,
    TRACKER_BUCKETS,
    TRACKER_ITERATION,
    TRACKER_KINDS,
    TRACKER_ORGANIZATION,
    TRACKER_PROJECT,
    TRACKER_TAG_BLOCKED,
    TRACKER_TAG_NEW,
    TRACKER_TEAM,
    TRACKER_TOKEN_FILE,
    tracker_state,
    tracker_state_also,
    tracker_tag,
    tracker_type,
)

# The text that names no value of a key of free text, as a listing shows a key that is not set.
NONE_WORD = "none"

# The keys of free text, each a key of the configuration whose value is a text of the developer.
FREE_TEXT: frozenset[str] = frozenset(
    (
        ABOUT_EXCLUDE,
        ABOUT_REGIONS,
        DEVELOPMENT_GATE,
        DEVELOPMENT_LINT,
        DELIVERY_INSTALL,
        DEVELOPMENT_TEST_PATHS,
        DEVELOPMENT_SHARED_PATHS,
        ARCHIVE_BOARD,
        TRACKER_AREA,
        TRACKER_ITERATION,
        TRACKER_ORGANIZATION,
        TRACKER_PROJECT,
        TRACKER_TEAM,
        TRACKER_TOKEN_FILE,
        *(tracker_type(kind) for kind in TRACKER_KINDS),
        *(tracker_tag(kind) for kind in TRACKER_KINDS),
        TRACKER_TAG_BLOCKED,
        TRACKER_TAG_NEW,
        *(tracker_state(bucket) for bucket in TRACKER_BUCKETS),
        *(tracker_state_also(bucket) for bucket in TRACKER_BUCKETS),
    )
)


def none_refusal(name: str, text: str) -> str | None:
    """The line refusing the value none for the key of free text of that name; None otherwise."""
    if text != NONE_WORD or name not in FREE_TEXT:
        return None
    return (
        f'{name} is "{NONE_WORD}": {NONE_WORD} is how a key that is not set is shown;'
        f" fgraph config unset {name} clears it"
    )
