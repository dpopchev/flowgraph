"""The tracker a record mirrors its items in: the plan of their counterparts."""

from flowgraph.graph import nodes_and_edges
from flowgraph.record.tracker import Tracker
from flowgraph.store.store import Store
from flowgraph.tracker.plan import KINDS, PlanRow, plan_text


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


__all__ = ["KINDS", "PlanRow", "plan_output", "plan_text"]
