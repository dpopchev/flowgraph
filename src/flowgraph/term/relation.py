"""The two kinds of relation between terms, held once: a term is a kind of another or part of it.

A term is related to another by is-a or part-of, the words of RelationKind; the term model reads
them from here, and a relation a user declared is flowgraph.term.declared.
"""

from enum import StrEnum


class RelationKind(StrEnum):
    """The two kinds of relation between terms: a term is a kind of another or part of it."""

    IS_A = "is-a"
    PART_OF = "part-of"


# The kinds of relation a term takes, the members of RelationKind in their order.
KINDS = tuple(RelationKind)
