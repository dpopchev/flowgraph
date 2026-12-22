"""The description of a Feature or work item as the tracker reads it, read in one place."""

from flowgraph.item.id import parse_work_item_id_of_any_kind
from flowgraph.parent import parse_feature_id
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.work_kind import WorkKind


def described(store: Store, node_id: str, kind: str) -> str:
    """The description of the Feature or work item of the id, of the kind the node names."""
    if kind == WorkKind.FEATURE:
        return store.features.load_feature(parse_feature_id(node_id)).description
    return store.load_work_item(parse_work_item_id_of_any_kind(node_id, HELD_KINDS)).description
