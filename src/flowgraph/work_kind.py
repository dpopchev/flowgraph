"""The six kinds of item of a record, each the word a file and a command write, held once here.

This module imports nothing of flowgraph, so every package reads it without a cycle between them.
"""

from enum import StrEnum


class WorkKind(StrEnum):
    """The kinds of item of a record: a Feature, a Story, a Bug, a Spike, an Upkeep and a Risk.

    The members are in the order the keys of the configuration name them (tracker.type-KIND).
    A Feature is no work item: it groups them; the kinds an add of a work item takes are the
    members but FEATURE.
    """

    FEATURE = "feature"
    STORY = "story"
    BUG = "bug"
    SPIKE = "spike"
    UPKEEP = "upkeep"
    RISK = "risk"


# The four kinds of work item every command reads; a Risk is read by the commands taught to.
WORK_ITEMS = frozenset({WorkKind.STORY, WorkKind.UPKEEP, WorkKind.BUG, WorkKind.SPIKE})

# The kinds of work item a record holds, the Risk too.
HELD = WORK_ITEMS | {WorkKind.RISK}
