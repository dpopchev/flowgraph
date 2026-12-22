"""The graph of a record: its nodes, its typed edges and its knowledge lines, as one JSON document.

A view: it reads the record as plain data and changes nothing. A node is a Feature, a criterion
of it that a work item realizes, a work item, a Task or a term, with its id, its kind, its title
-- the meaning of a term -- and its bucket where it has one. A Task node also holds its state, as
status writes it; a term node and a line node hold their side, project or process, null for a
line placed on no side, and a term node holds its category too where the term has one. An edge
has a kind and two ends, from and to: a work item is under a Feature
and realizes its criterion, a Task is of its work item, a work item depends on, was filed
during, is superseded by or amends another, a term is a kind of or part of another or related
to one by a relation a user declared (graph.declared), and a work item or a Feature is about a
term. A knowledge line with a ref is a node, its
bucket superseded when a later line supersedes it; it is noted on its item, about its terms and
supersedes the lines it names. A live line governs its files, each a node, and a Task names a
file as the brief reads it (rule_parts). The knowledge lines are a list of their own, each with
its ref. The nodes are in the order of their ids, the edges in the order of their kinds as listed
here and then of their ends, the lines by item and time, so two runs on one record print the same
bytes. Given a side, the document is cut to it last (graph.side), after the relations of the whole
record are read: a node outside the side holds outside true, and the document names the side.
"""

import json
from collections.abc import Iterable, Mapping, Sequence

from flowgraph.across.knowledge_list import KnowledgeEntry, collected
from flowgraph.across.relation_depends import record_standing
from flowgraph.feature import feature_bucket
from flowgraph.feature.realizes import criterion_at
from flowgraph.graph.declared import DECLARED, declared_kind, edge_part, kind_of
from flowgraph.graph.rules import rule_parts
from flowgraph.graph.side import cut_to_side, lines_of_side
from flowgraph.parent import feature_id_text, parse_feature_id
from flowgraph.status import rows_by_id
from flowgraph.status.buckets import BUCKETS
from flowgraph.status.rows import held_rows_by_id
from flowgraph.store.store import Store
from flowgraph.task import StateName, TaskRow
from flowgraph.term.process import term_of
from flowgraph.work_item import WorkItemId, WorkItemRow
from flowgraph.work_kind import WorkKind

# The one format of the graph, and the default.
JSON = "json"

# The kinds of edge, in the order the document lists them.
EDGES = (
    "under",
    "realizes",
    "task of",
    "depends on",
    "filed during",
    "superseded by",
    "supersedes",
    "amends",
    "is a",
    "part of",
    DECLARED,
    "about",
    "noted on",
    "governs",
    "names",
)

type Node = dict[str, str | None]
type Edge = tuple[str, str, str]


class FormatError(ValueError):
    """A format of the graph that is none there is."""


def chosen_format(format_: str) -> str:
    """The format of the graph asked for.

    Raises FormatError naming the word when it is not json.
    """
    if format_ != JSON:
        raise FormatError(f"--format {format_!r} is not {JSON}, the one format of the graph")
    return format_


def _node(id_: str, kind: str, title: str, bucket: str | None = None) -> Node:
    """A node as the document writes it: its keys are always these four, in this order."""
    return {"id": id_, "kind": kind, "title": title, "bucket": bucket}


def task_node(task: TaskRow, item_state: str) -> Node:
    """The node of a Task: the four keys of a node, then its state as status writes it.

    Its bucket is the one `fgraph show` lists it in, Removed with its work item; the state tells
    a started Task from a blocked one, both in InProgress.
    """
    held = StateName.REMOVED if item_state == StateName.REMOVED else task.state
    bucket = next(name for name, states in BUCKETS if held in states)
    return {**_node(task.id, "task", task.title, bucket), "state": task.state}


def _feature_parts(
    store: Store, rows: Mapping[WorkItemId, WorkItemRow]
) -> tuple[list[Node], list[Edge]]:
    """The node of every Feature, its edges to its terms, and the node of each criterion realized.

    A criterion is a node only where a work item realizes it, under the id FEATURE:N.

    It is given the rows of the record, read once, and reads none of its own.
    """
    nodes: list[Node] = []
    edges: list[Edge] = []
    for text in store.features.find_feature_ids():
        held = store.features.load_feature(parse_feature_id(text))
        named = feature_id_text(held.id)
        states = [row.state for row in rows.values() if row.parent == named]
        nodes.append(_node(text, WorkKind.FEATURE.value, held.title, feature_bucket(held, states)))
        edges += [("about", text, term) for term in held.about]
        places = {row.realizes for row in rows.values() if row.parent == named and row.realizes}
        for place in sorted(places):
            criterion = criterion_at(held.criteria, place)
            if criterion:
                nodes.append(_node(criterion_id(text, place), "criterion", criterion))
    return nodes, edges


def criterion_id(feature: str, place: int) -> str:
    """The id of a criterion node: its Feature, a colon, its place counted from 1.

    Not a hash: FEATURE#N is the ref of a knowledge line.
    """
    return f"{feature}:{place}"


def _item_parts(
    store: Store, rows: Mapping[WorkItemId, WorkItemRow]
) -> tuple[list[Node], list[Edge]]:
    """The nodes of every work item and Task of the record, and the edges the items name.

    It is given the rows of the record, read once, and reads none of its own.
    """
    standing = record_standing(store, held_rows_by_id)
    nodes: list[Node] = []
    edges: list[Edge] = []
    for item_id, row in rows.items():
        nodes.append(_node(row.id, item_id.kind.noun.lower(), row.title, standing[row.id].bucket))
        named = [
            ("under", row.parent),
            ("realizes", criterion_id(row.parent, row.realizes) if row.realizes else ""),
            *(("depends on", each) for each in row.depends_on),
            ("filed during", row.filed_during),
            ("superseded by", row.superseded_by),
            ("amends", row.amends),
            *(("about", term) for term in row.about),
        ]
        edges += [(kind, row.id, to) for kind, to in named if to]
        for task in row.tasks:
            nodes.append(task_node(task, row.state))
            edges.append(("task of", task.id, row.id))
    return nodes, edges


def _term_parts(store: Store) -> tuple[list[Node], list[Edge]]:
    """The node of every term of the record, and its edges to the terms it is a kind or part of
    and to those it is related to by a relation a user declared."""
    nodes: list[Node] = []
    edges: list[Edge] = []
    for name in store.terms.find_term_names():
        term = store.terms.load_term(name)
        held = {**_node(name, "term", term.meaning), "side": term_of(name, term.side).value}
        if term.category is not None:
            held["category"] = term.category.value
        nodes.append(held)
        edges += [("is a", name, each) for each in term.is_a]
        edges += [("part of", name, each) for each in term.part_of]
        edges += [(declared_kind(by), name, to) for by, to in term.relations]
    return nodes, edges


def _line(entry: KnowledgeEntry) -> dict[str, str | list[str] | None]:
    """A knowledge line as the document writes it."""
    return {
        "item": entry.item,
        "kind": entry.kind,
        "noted": entry.noted.isoformat(),
        "text": entry.text,
        "about": entry.about,
        "governs": entry.governs,
        "ref": entry.ref or None,
        "side": entry.side or None,
    }


def _edges_in_order(edges: Iterable[Edge]) -> list[dict[str, str]]:
    """The edges as the document writes them, by the order of their kinds, then their ends.

    An edge a user declared is of the kind relation, its name under the key relation; two of one
    pair of terms are in the order of their names.
    """
    place = {kind: at for at, kind in enumerate(EDGES)}
    ordered = sorted(set(edges), key=lambda edge: (place[kind_of(edge[0])], *edge[1:], edge[0]))
    return [edge_part(kind, start, end) for kind, start, end in ordered]


def nodes_and_edges(store: Store) -> tuple[list[Node], list[Edge]]:
    """Every node and every edge of the record, in no order: the plain data the views read.

    An edge realizes is left out where its criterion is no node, the Feature holding none there.
    """
    parts = [
        _feature_parts(store, rows_by_id(store)),
        _item_parts(store, held_rows_by_id(store)),
        _term_parts(store),
    ]
    nodes = [node for part in parts for node in part[0]]
    held = {str(node["id"]) for node in nodes}
    edges = [edge for part in parts for edge in part[1]]
    return nodes, [edge for edge in edges if edge[0] != "realizes" or edge[2] in held]


def graph_text(format_: str, store: Store, side: str | None = None) -> str:
    """The text fgraph graph gives: the nodes, the edges and the knowledge lines, as JSON.

    Raises FormatError when the format is not json. Nothing is written. Given a side, the nodes of
    that side alone, the edges that touch it and the lines of it, each node outside it marked, and
    the document names the side; the relations of the whole record are checked before.
    """
    chosen_format(format_)
    nodes, edges = nodes_and_edges(store)
    entries = collected(store)
    line_nodes, line_edges = rule_parts(entries, held_rows_by_id(store))
    nodes += line_nodes
    edges += line_edges
    shown: Sequence[Mapping[str, object]] = [*nodes]
    if side:
        shown, edges = cut_to_side(nodes, list(edges), side)
        entries = lines_of_side(entries, side)
    lines = sorted(entries, key=lambda entry: (entry.item, entry.noted))
    document: dict[str, object] = {
        "nodes": sorted(shown, key=lambda node: str(node["id"])),
        "edges": _edges_in_order(edges),
        "knowledge": [_line(entry) for entry in lines],
    }
    if side:
        document["side"] = side
    return json.dumps(document, indent=2) + "\n"
