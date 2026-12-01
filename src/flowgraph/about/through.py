"""What fgraph about --through lists in place of the links: what is reached through several edges.

Of a work item, every work item it waits for through depends on (S-0176); of the ref of a
knowledge line, what it touched (S-0177). A shell of the view: it
reads the record as plain data and writes nothing.
"""

from flowgraph.about.document import JSON, TEXT, chosen_about_format
from flowgraph.about.touched import line_touched, touched_json, touched_text
from flowgraph.about.waits import Waiting, Waits, waits_json, waits_text
from flowgraph.item.id import ItemIdError, id_spelled, parse_shown_id
from flowgraph.knowledge.list import collected
from flowgraph.record.store import KINDS, Store
from flowgraph.relation import waits_through
from flowgraph.relation.depends import record_standing
from flowgraph.status import rows_by_id
from flowgraph.work_item import WorkItemId


class AboutThroughError(ValueError):
    """A text --through of fgraph about is not answered for."""


# The refusal of a text that is no id of a work item, with the text in place of {item}.
THROUGH_TAKES = (
    "--through is answered for a work item or the ref of a knowledge line: {item} is neither"
)


def through_item(item: str, store: Store, format_: str = TEXT) -> str:
    """What the work item waits for through depends on, as text or as JSON.

    The format is chosen first, so one that is none is refused before the record is read. Raises
    AboutThroughError for a text that is no id of a work item, a Feature id included, and the
    refusal of `fgraph show` for an id the record holds no work item of.
    """
    chosen = chosen_about_format(format_)
    if "#" in item:
        return _line_touched(item, store, chosen)
    try:
        placed = parse_shown_id(item)
    except ItemIdError as error:
        raise AboutThroughError(THROUGH_TAKES.format(item=item)) from error
    if not isinstance(placed, WorkItemId):
        raise AboutThroughError(THROUGH_TAKES.format(item=item))
    detail = store.find_work_item_detail(placed)
    titles = {row.id: row.title for row in rows_by_id(store).values()}
    waiting = tuple(
        Waiting(each.id, each.bucket, titles[each.id], each.via)
        for each in waits_through(detail.id, record_standing(store))
    )
    kinds = {kind.prefix: kind.noun.lower() for kind in KINDS}
    waits = Waits(detail.id, kinds[detail.id.partition("-")[0]], detail.title, waiting)
    return waits_json(waits) if chosen == JSON else waits_text(waits)


def _line_touched(text: str, store: Store, chosen: str) -> str:
    """What the knowledge line of the ref in the text touched; the ref is read in any spelling."""
    item, mark, place = text.rpartition("#")
    ref = f"{id_spelled(item)}{mark}{place}"
    touched = line_touched(ref, collected(store), rows_by_id(store).values())
    if touched is None:
        raise AboutThroughError(
            f"{text} is no knowledge line of the record: "
            "fgraph knowledge lists each line with its ref"
        )
    return touched_json(touched) if chosen == JSON else touched_text(touched)
