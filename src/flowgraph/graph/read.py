"""The relations of a record checked as it is read: each names what the record holds.

A relation is checked at the write by the command that makes it; a file edited by hand or merged
can still name an id or a term that is not in the record, or close a cycle of what depends on what
or of one kind between terms, or close a cycle of the knowledge lines that supersede one another.
This reads every edge of the record as plain data, those of
`flowgraph.graph` and the terms its knowledge lines are about, and refuses the first that is
broken, naming the file that holds it; a relation a user declared names a term as its name and as
its end, and may close a cycle; a Risk is a node of the graph and its lines are lines of the
record for a supersedes. A relation that names a work item the write
would refuse is broken too: an amends of a work item that is not completed. It reads and writes
nothing else.
"""

from collections.abc import Callable, Mapping
from pathlib import Path

from flowgraph.across.knowledge_list import collected
from flowgraph.edge_kind import EdgeKind
from flowgraph.feature.file import feature_file
from flowgraph.graph.declared import declared_name
from flowgraph.graph.view import Edge, nodes_and_edges
from flowgraph.item.id import parse_work_item_id_of_any_kind
from flowgraph.parent import parse_feature_id
from flowgraph.status.buckets import COMPLETED_BUCKET
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.term import term_file
from flowgraph.work_item import work_item_path
from flowgraph.work_kind import HELD, WORK_ITEMS, WorkKind

# The ids the work items of other worktrees hold, asked for only when an id is missing.
Elsewhere = Callable[[], frozenset[str]]

TERM = "term"

# What the end of each kind of edge must be, and what the refusal calls the relation.
ENDS: dict[str, frozenset[str]] = {
    EdgeKind.UNDER: frozenset({WorkKind.FEATURE}),
    EdgeKind.DEPENDS_ON: WORK_ITEMS,
    EdgeKind.FILED_DURING: HELD,
    EdgeKind.SUPERSEDED_BY: WORK_ITEMS,
    EdgeKind.AMENDS: WORK_ITEMS,
    EdgeKind.IS_A: frozenset({TERM}),
    EdgeKind.PART_OF: frozenset({TERM}),
    EdgeKind.ABOUT: frozenset({TERM}),
    EdgeKind.RELATION: frozenset({TERM}),
}
NAMED: dict[str, str] = {EdgeKind.UNDER: "parent"}

# The kinds of edge that must not close a cycle.
ACYCLIC = (EdgeKind.DEPENDS_ON, EdgeKind.IS_A, EdgeKind.PART_OF)


class RelationReadError(ValueError):
    """A relation of the record read that names nothing, or closes a cycle."""


def find_cycle(follows: Mapping[str, list[str]]) -> list[str] | None:
    """The first cycle of the graph that maps each id to the ids it follows; None when it has none.

    The cycle is listed from where it is found and ends on the id it starts from. The ids are
    tried in order, so one record gives one answer.
    """
    done: set[str] = set()
    for start in sorted(follows):
        path: list[str] = []
        stack = [(start, iter(sorted(follows.get(start, []))))]
        on_path = {start}
        path.append(start)
        while stack:
            node, pending = stack[-1]
            following = next(pending, None)
            if following is None:
                stack.pop()
                path.pop()
                on_path.discard(node)
                done.add(node)
            elif following in on_path:
                return [*path[path.index(following) :], following]
            elif following not in done:
                stack.append((following, iter(sorted(follows.get(following, [])))))
                path.append(following)
                on_path.add(following)
    return None


def _file_of(record: Path, id_: str, kinds: Mapping[str, str]) -> Path:
    """The file of the Feature, the work item or the term of that id in the record."""
    match kinds.get(id_):
        case WorkKind.FEATURE:
            return feature_file(record, parse_feature_id(id_))
        case "term":
            return term_file(record, id_)
        case _:
            return work_item_path(record, parse_work_item_id_of_any_kind(id_, HELD_KINDS))


def _names(
    edge: Edge, kinds: Mapping[str, str], buckets: Mapping[str, str | None], elsewhere: Elsewhere
) -> str | None:
    """What is wrong with the end of the edge: the end it names; None when it is as it must be.

    An amends must name a work item that is completed, as the write does; the others are as they
    were.
    """
    kind, _, end = edge
    ends = ENDS[kind]
    if kinds.get(end) in ends:
        if kind == EdgeKind.AMENDS and buckets.get(end) != COMPLETED_BUCKET:
            return f"amends names {end}, which is not completed"
        return None
    if end not in kinds:
        if ends in (WORK_ITEMS, HELD) and end in elsewhere():
            return None
        return f"{NAMED.get(kind, kind)} names {end}, which is not in the record"
    return f"{NAMED.get(kind, kind)} names {end}, which is not a {' or '.join(sorted(ends))}"


def check_relations(record: Path, store: Store, elsewhere: Elsewhere) -> None:
    """Check every relation of the record: what each names is in it and, for an amends, completed,
    and no cycle is closed.

    The work items of the other worktrees, read through elsewhere, are in the record too: a work
    item one holds is not a missing id. Raises RelationReadError with one line, the file that
    holds the relation first, for the first relation in the order of its kind and its ends that
    names an id or a term the record does not hold, or an amends of a work item not completed,
    then for the first cycle; the cycle of supersedes is checked after the others (S-0171), then
    a supersedes naming a line the record does not hold. Nothing is written.
    """
    nodes, edges = nodes_and_edges(store)
    kinds = {str(node["id"]): str(node["kind"]) for node in nodes}
    buckets = {str(node["id"]): node["bucket"] for node in nodes}
    every = collected(store)
    entries = [entry for entry in every if entry.item in kinds]
    lines = [(EdgeKind.ABOUT, entry.item, term) for entry in entries for term in entry.about]
    declared = [
        (EdgeKind.RELATION, start, each)
        for kind, start, end in edges
        if (name := declared_name(kind)) is not None
        for each in (name, end)
    ]
    named = sorted({edge for edge in [*edges, *lines, *declared] if edge[0] in ENDS})
    for edge in named:
        refused = _names(edge, kinds, buckets, elsewhere)
        if refused is not None:
            raise RelationReadError(f"{_file_of(record, edge[1], kinds)}: {refused}")
    for kind in ACYCLIC:
        follows: dict[str, list[str]] = {}
        for each, start, end in named:
            if each == kind:
                follows.setdefault(start, []).append(end)
        cycle = find_cycle(follows)
        if cycle is not None:
            path = _file_of(record, cycle[0], kinds)
            raise RelationReadError(f"{path}: {kind} closes a cycle: {' -> '.join(cycle)}")
    supersedes = {
        entry.ref: list(entry.supersedes) for entry in every if entry.ref and entry.supersedes
    }
    cycle = find_cycle(supersedes)
    if cycle is not None:
        path = _file_of(record, cycle[0].partition("#")[0], kinds)
        raise RelationReadError(f"{path}: supersedes closes a cycle: {' -> '.join(cycle)}")
    held = {entry.ref for entry in every if entry.ref}
    for entry in every:
        for ref in entry.supersedes:
            if ref not in held:
                path = _file_of(record, entry.item, kinds)
                message = f"{path}: supersedes names {ref}, which no line of the record holds"
                raise RelationReadError(message)
