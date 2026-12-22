"""The edges of the relations a user declared, in the graph beside those of the fixed kinds.

The kind of such an edge is relation whatever its name, which the document writes under the key
relation, so a relation named as a fixed kind, about or under, is never read as one. Inside the
graph its kind is held as relation, a space and the name, which no fixed kind starts with, so an
edge stays three texts and two relations of one pair of terms stay two edges.
"""

from flowgraph.edge_kind import EdgeKind


def declared_kind(name: str) -> str:
    """The kind the graph holds for an edge of the declared relation of that name."""
    return f"{EdgeKind.RELATION} {name}"


def declared_name(kind: str) -> str | None:
    """The name of the declared relation the kind of an edge holds; None for a fixed kind."""
    head, _, name = kind.partition(" ")
    return name if head == EdgeKind.RELATION and name else None


def kind_of(kind: str) -> str:
    """The kind the document writes: relation for a declared one, the kind itself otherwise."""
    return kind if declared_name(kind) is None else EdgeKind.RELATION.value


def edge_part(kind: str, start: str, end: str) -> dict[str, str]:
    """An edge as the document writes it: its kind, its ends, and the name of a declared one."""
    name = declared_name(kind)
    part = {"kind": kind_of(kind), "from": start, "to": end}
    return part if name is None else {**part, EdgeKind.RELATION.value: name}
