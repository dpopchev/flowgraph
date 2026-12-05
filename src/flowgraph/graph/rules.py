"""The rules of a record as graph parts: the live lines that govern, their files and the Tasks.

A pure function of the live lines and the rows of the record; it reads no store. The node and the
edge are written as plain data, in the shapes of the graph view, which imports this module.
"""

from collections.abc import Mapping, Sequence

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.brief.model import named_paths
from flowgraph.work_item import WorkItemId, WorkItemRow

type Node = dict[str, str | None]
type Edge = tuple[str, str, str]


def rule_parts(
    entries: Sequence[KnowledgeEntry], rows: Mapping[WorkItemId, WorkItemRow]
) -> tuple[list[Node], list[Edge]]:
    """The nodes and edges of the lines that have a ref and govern, as the graph holds them.

    A line is a node under its ref and a file a node under its path, once however many lines
    govern it; a line governs each path it names, and a Task names a governed path as the brief
    reads a Task naming one. The entries are the live lines: no other is judged here.
    """
    nodes: list[Node] = []
    edges: list[Edge] = []
    paths: list[str] = []
    for entry in entries:
        if not entry.ref or not entry.governs:
            continue
        nodes.append({"id": entry.ref, "kind": "line", "title": entry.text, "bucket": None})
        edges += [("governs", entry.ref, path) for path in entry.governs]
        paths += [path for path in entry.governs if path not in paths]
    nodes += [{"id": path, "kind": "file", "title": path, "bucket": None} for path in paths]
    for row in rows.values():
        for task in row.tasks:
            edges += [("names", task.id, path) for path in named_paths(paths, [task])]
    return nodes, edges
