"""The tracker a record mirrors its items in: the plan of their counterparts, and their push."""

from flowgraph.feature.state import named_feature
from flowgraph.graph import nodes_and_edges
from flowgraph.item.commands import Written
from flowgraph.item.id import parse_work_item_id_of_any_kind
from flowgraph.parent import parse_feature_id
from flowgraph.record.tracker import Tracker
from flowgraph.status import rows_by_id
from flowgraph.store.store import Store
from flowgraph.tracker.plan import KINDS, PlanRow, plan_text
from flowgraph.tracker.port import ExternalName, OpenTracker
from flowgraph.tracker.push import PushRow, ToCreate, named_under, to_create, tracker_access
from flowgraph.work_item.external import named_work_item

# The message of the commit of the names a push keeps.
MESSAGE = "chore: keep the external names of the counterparts pushed"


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


def _external_names(store: Store) -> dict[str, str]:
    """The external name of every Feature and work item that has one, under its id."""
    names = {row.id: row.external_name for row in rows_by_id(store).values() if row.external_name}
    for text in store.features.find_feature_ids():
        held = store.features.load_feature(parse_feature_id(text)).external_name
        if held is not None:
            names[text] = held
    return names


def push_rows(store: Store) -> list[PushRow]:
    """Every Feature and work item of the record as a row of the push, in no order."""
    nodes, edges = nodes_and_edges(store)
    under = {start: end for kind, start, end in edges if kind == "under"}
    names = _external_names(store)
    return [
        PushRow(
            str(node["id"]),
            str(node["kind"]),
            node["bucket"],
            str(node["title"]),
            under.get(str(node["id"])),
            names.get(str(node["id"])),
        )
        for node in nodes
        if node["kind"] in KINDS
    ]


def _keep_name(store: Store, each: ToCreate, name: ExternalName) -> None:
    """Save the item of the counterpart created, holding the name the tracker gave it."""
    if each.kind == "feature":
        feature = store.features.load_feature(parse_feature_id(each.id))
        store.features.save_feature(named_feature(feature, name))
        return
    item = store.load_work_item(parse_work_item_id_of_any_kind(each.id))
    store.save_work_item(named_work_item(item, name))


def push_written(store: Store, tracker: Tracker, open_tracker: OpenTracker) -> Written:
    """Create the counterpart of each Feature and work item, and keep its name on its item.

    The Features are created first, so a work item is created under the counterpart of its
    Feature. Each item created is saved with its external name; what the write says is a line
    per counterpart, its id and its name. Raises ConfigError as the plan does before the tracker
    is opened, so nothing is sent then, and TrackerError when the tracker refuses or fails.
    """
    creating = to_create(push_rows(store), tracker)
    create = open_tracker(tracker_access(tracker))
    names: dict[str, ExternalName] = {}
    for each in creating:
        names[each.id] = create(named_under(each, names))
        _keep_name(store, each, names[each.id])
    return Written("".join(f"{item}\t{name}\n" for item, name in names.items()), MESSAGE)


__all__ = ["KINDS", "PlanRow", "plan_output", "plan_text", "push_written"]
