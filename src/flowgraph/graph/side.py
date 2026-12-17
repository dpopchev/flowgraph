"""The graph of one side alone: the nodes of a side, the edges that touch it, the rest marked.

A pure function of the nodes, the edges and the knowledge lines of the whole graph, cut after the
relations of the record are checked. A node is of the side its own key says (a term, a line), the
process otherwise; a line placed on no side is of the process. An edge with one end of the side
stays, its other end a node marked `outside`; an edge whose two ends are both outside the side,
and a node only such an edge reaches, are dropped.
"""

from collections.abc import Iterable, Mapping, Sequence

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.side import TermOf

type Node = Mapping[str, object]
type Edge = tuple[str, str, str]

# The key a node outside the side holds, true; a node of the side has none.
OUTSIDE = "outside"


def side_of(node: Node) -> str:
    """The side of a node: its own for a term or a line, the process for a line with none."""
    return str(node.get("side") or TermOf.PROCESS.value)


def cut_to_side(
    nodes: Iterable[Node], edges: Sequence[Edge], side: str
) -> tuple[list[dict[str, object]], list[Edge]]:
    """The nodes of the side and those its edges reach, the latter marked, and the edges kept."""
    held = list(nodes)
    inside = {str(node["id"]) for node in held if side_of(node) == side}
    kept = [edge for edge in edges if edge[1] in inside or edge[2] in inside]
    reached = inside | {end for edge in kept for end in edge[1:]}
    cut = [
        {**node} if str(node["id"]) in inside else {**node, OUTSIDE: True}
        for node in held
        if str(node["id"]) in reached
    ]
    return cut, kept


def lines_of_side(entries: Iterable[KnowledgeEntry], side: str) -> list[KnowledgeEntry]:
    """The knowledge lines of the side, a line with none being of the process."""
    return [entry for entry in entries if (entry.side or TermOf.PROCESS.value) == side]
