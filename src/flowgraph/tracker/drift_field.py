"""The fields of a counterpart a drift is found in, each its word as a drift line and the file of
what a push last wrote name it."""

from enum import StrEnum


class DriftField(StrEnum):
    """A field of a counterpart that may drift: the title, the description, the state, or the
    blocked tag, in the order the blocks of one item are printed."""

    TITLE = "title"
    DESCRIPTION = "description"
    STATE = "state"
    BLOCKED = "blocked"
