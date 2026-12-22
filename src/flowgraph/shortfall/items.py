"""The items of a record about no term: a view of the nodes and the edges of the graph."""

from collections.abc import Iterable

from flowgraph.edge_kind import EdgeKind
from flowgraph.graph import Edge
from flowgraph.graph.view import Node
from flowgraph.shortfall.model import Finding
from flowgraph.status.buckets import BUCKETS, REMOVED_BUCKET
from flowgraph.work_kind import WorkKind

# The kinds of node that are items: a Feature, the four work items and a Risk, never a Task or
# a term.
ITEM_KINDS = frozenset(WorkKind)

# The buckets listed, in the order of the flow; a removed item is no longer worked or read.
LISTED = tuple(name for name, _ in BUCKETS if name != REMOVED_BUCKET)


def items_about_no_term(nodes: Iterable[Node], edges: Iterable[Edge]) -> list[Finding]:
    """The Features, work items and Risks of a listed bucket with no `about` edge, by bucket."""
    tagged = {start for kind, start, _ in edges if kind == EdgeKind.ABOUT}
    found = [
        node
        for node in nodes
        if node["kind"] in ITEM_KINDS and node["id"] not in tagged and node["bucket"] in LISTED
    ]
    ordered = sorted(found, key=lambda node: (LISTED.index(str(node["bucket"])), str(node["id"])))
    return [Finding(str(node["id"]), str(node["bucket"]), str(node["title"])) for node in ordered]
