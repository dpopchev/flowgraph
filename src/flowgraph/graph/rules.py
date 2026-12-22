"""The rules of a record as graph parts: the lines, their edges, their files and the Tasks.

A pure function of the lines and the rows of the record; it reads no store. The node and the
edge are written as plain data, in the shapes of the graph view, which imports this module.
"""

from collections.abc import Mapping, Sequence

from flowgraph.across.knowledge_list import KnowledgeEntry, live_entries
from flowgraph.brief.model import named_paths
from flowgraph.edge_kind import EdgeKind
from flowgraph.work_item import WorkItemId, WorkItemRow

type Node = dict[str, str | None]
type Edge = tuple[str, str, str]


def rule_parts(
    entries: Sequence[KnowledgeEntry], rows: Mapping[WorkItemId, WorkItemRow]
) -> tuple[list[Node], list[Edge]]:
    """The nodes and edges of the lines that have a ref, as the graph holds them.

    A line is a node under its ref, its bucket null when live and superseded when a later line
    supersedes it; it is noted on its item, about each of its terms and supersedes each line it
    names. Only a live line governs its files, each a node under its path, once however many
    lines govern it; a Task names a governed path as the brief reads a Task naming one. The
    entries are every line: which are live is judged here.
    """
    nodes: list[Node] = []
    edges: list[Edge] = []
    paths: list[str] = []
    live = {id(entry) for entry in live_entries(entries)}
    for entry in entries:
        if not entry.ref:
            continue
        bucket = None if id(entry) in live else "superseded"
        side = entry.side or None
        nodes.append(
            {"id": entry.ref, "kind": "line", "title": entry.text, "bucket": bucket, "side": side}
        )
        edges.append((EdgeKind.NOTED_ON, entry.ref, entry.item))
        edges += [(EdgeKind.ABOUT, entry.ref, term) for term in entry.about]
        edges += [(EdgeKind.SUPERSEDES, entry.ref, each) for each in entry.supersedes]
        if bucket is None:
            edges += [(EdgeKind.GOVERNS, entry.ref, path) for path in entry.governs]
            paths += [path for path in entry.governs if path not in paths]
    nodes += [{"id": path, "kind": "file", "title": path, "bucket": None} for path in paths]
    for row in rows.values():
        for task in row.tasks:
            edges += [(EdgeKind.NAMES, task.id, path) for path in named_paths(paths, [task])]
    return nodes, edges
