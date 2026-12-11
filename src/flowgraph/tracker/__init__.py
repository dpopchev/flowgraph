"""The tracker a record mirrors its items in: the plan of their counterparts, and their push."""

from flowgraph.graph import nodes_and_edges
from flowgraph.record.tracker import Tracker
from flowgraph.store.store import Store
from flowgraph.tracker.plan import KINDS, PlanRow, plan_text
from flowgraph.tracker.port import ExternalName, OpenTracker
from flowgraph.tracker.push import PushRow, named_under, to_create, tracker_access


def plan_output(store: Store, tracker: Tracker) -> str:
    """The plan of the counterparts of the Features and work items; nothing is written.

    Raises ConfigError as plan_text does.
    """
    nodes, _ = nodes_and_edges(store)
    rows = [
        PlanRow(str(node["id"]), str(node["kind"]), node["bucket"])
        for node in nodes
        if node["kind"] in KINDS
    ]
    return plan_text(rows, tracker)


def push_rows(store: Store) -> list[PushRow]:
    """Every Feature and work item of the record as a row of the push, in no order."""
    nodes, edges = nodes_and_edges(store)
    under = {start: end for kind, start, end in edges if kind == "under"}
    return [
        PushRow(
            str(node["id"]),
            str(node["kind"]),
            node["bucket"],
            str(node["title"]),
            under.get(str(node["id"])),
        )
        for node in nodes
        if node["kind"] in KINDS
    ]


def push_output(store: Store, tracker: Tracker, open_tracker: OpenTracker) -> str:
    """Create the counterpart of each Feature and work item: a line per one, its id and name.

    The Features are created first, so a work item is created under the counterpart of its
    Feature. Raises ConfigError as the plan does before the tracker is opened, so nothing is
    sent then, and TrackerError when the tracker refuses or fails.
    """
    creating = to_create(push_rows(store), tracker)
    create = open_tracker(tracker_access(tracker))
    names: dict[str, ExternalName] = {}
    for each in creating:
        names[each.id] = create(named_under(each, names))
    return "".join(f"{item}\t{name}\n" for item, name in names.items())


__all__ = ["KINDS", "PlanRow", "plan_output", "plan_text", "push_output"]
