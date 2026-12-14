"""The terms of the process of fgraph: the 22 names it holds, apart from those of a project.

A term is of the process when its name is one of PROCESS, of the side its file says otherwise,
the project when it says none. The meanings stay in the record, where each project words them,
and this set is the one place a name of the process is written.
"""

from enum import Enum

PROCESS = frozenset(
    {
        "backlog",
        "blocked",
        "bucket",
        "bug",
        "completed",
        "criterion",
        "delivery",
        "development",
        "feature",
        "gate",
        "in-progress",
        "knowledge-line",
        "landing",
        "planned",
        "record",
        "removed",
        "spike",
        "story",
        "task",
        "term",
        "upkeep",
        "work-item",
    }
)


class TermOf(Enum):
    """The side of a term, each its heading in the list of terms."""

    PROJECT = "project"
    PROCESS = "process"


def term_of(name: str, held: TermOf = TermOf.PROJECT) -> TermOf:
    """The side of the term of that name: of the process when PROCESS holds it, else the held side.

    `held` is the side the file of the term says, the project when it says none.
    """
    return TermOf.PROCESS if name in PROCESS else held
