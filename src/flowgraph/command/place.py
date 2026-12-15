"""The place of a knowledge line: `fgraph place` sets its side once, on the line itself.

It loads the work item or the Feature of the line, replaces that one line with itself on the
side given and saves it. It runs on the store of a record, as `fgraph note` does.
"""

from dataclasses import replace

from flowgraph.across.feature_item import is_feature_id
from flowgraph.across.knowledge_place import line_found, side_set
from flowgraph.item.commands import MESSAGE, Written
from flowgraph.item.id import parse_work_item_id_of_any_kind
from flowgraph.parent import parse_feature_id
from flowgraph.store.store import HELD_KINDS, Store


def place_line(ref: str, side: str, store: Store) -> Written:
    """Set the side of the line of that ref, in any spelling of its id, and save its item.

    The side is the one the line is placed on, project or process. The text, ref, kind and mark
    of the line, and every other line, stay as noted. Raises LineRefError when the record holds
    no line of that ref and SideHeldError when the line holds a side; nothing is saved then.
    """
    where, _ = line_found(ref, store)
    if is_feature_id(where.item):
        feature = store.features.load_feature(parse_feature_id(where.item))
        lines = side_set(feature.knowledge, where.place, side)
        store.features.save_feature(replace(feature, knowledge=lines))
    else:
        item_id = parse_work_item_id_of_any_kind(where.item, HELD_KINDS)
        item = store.load_work_item(item_id)
        store.save_work_item(replace(item, knowledge=side_set(item.knowledge, where.place, side)))
    return Written(f"placed {where.ref} on {side}\n", MESSAGE.format(f"place {where.ref}"))
