"""The words of a knowledge line a tool of fgraph mcp takes: its kind, the kind of a note, its mark.

Each is one Enum, its member the word the record writes. A StrEnum is the word itself where the
command is built, as the one of a side in flowgraph.side.
"""

from enum import StrEnum


class LineKind(StrEnum):
    """The kind of a knowledge line: what the work learned, what was decided, what it changed."""

    FINDING = "finding"
    DECISION = "decision"
    DEVIATION = "deviation"


class NoteKind(StrEnum):
    """The kind of a note: one of the kinds of a line, or the progress of a Task."""

    FINDING = LineKind.FINDING.value
    DECISION = LineKind.DECISION.value
    DEVIATION = LineKind.DEVIATION.value
    PROGRESS = "progress"


class LineMark(StrEnum):
    """The mark a line may carry: it holds until superseded, or it is not settled."""

    STANDING = "standing"
    OPEN = "open"
