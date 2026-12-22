"""The kinds of edge of the graph, each the word the document prints, held once here.

This module imports nothing of flowgraph, so every package reads it without a cycle between them.
"""

from enum import StrEnum


class EdgeKind(StrEnum):
    """The fixed kinds of edge of the graph, in the order the document lists them.

    An edge a user declared is of the kind RELATION whatever its name, the name an open set the
    record holds beside these; graph.declared holds such an edge as RELATION, a space and the name,
    which no fixed kind starts with, and tells the two apart.
    """

    UNDER = "under"
    REALIZES = "realizes"
    TASK_OF = "task of"
    DEPENDS_ON = "depends on"
    FILED_DURING = "filed during"
    SUPERSEDED_BY = "superseded by"
    SUPERSEDES = "supersedes"
    AMENDS = "amends"
    IS_A = "is a"
    PART_OF = "part of"
    RELATION = "relation"
    ABOUT = "about"
    NOTED_ON = "noted on"
    GOVERNS = "governs"
    NAMES = "names"
