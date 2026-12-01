"""What fgraph about --through lists in place of the links: what is reached through several edges.

Of a work item, every work item it waits for through depends on (S-0176). A shell of the view: it
reads the record as plain data and writes nothing.
"""

from flowgraph.about.document import JSON, TEXT, chosen_about_format
from flowgraph.about.waits import Waiting, Waits, waits_json, waits_text
from flowgraph.item.id import ItemIdError, parse_shown_id
from flowgraph.record.store import KINDS, Store
from flowgraph.relation import waits_through
from flowgraph.relation.depends import record_standing
from flowgraph.status import rows_by_id
from flowgraph.work_item import WorkItemId


class AboutThroughError(ValueError):
    """A text --through of fgraph about is not answered for."""


# The refusal of a text that is no id of a work item, with the text in place of {item}.
THROUGH_TAKES = "--through is answered for a work item: {item} is not one"


def through_item(item: str, store: Store, format_: str = TEXT) -> str:
    """What the work item waits for through depends on, as text or as JSON.

    The format is chosen first, so one that is none is refused before the record is read. Raises
    AboutThroughError for a text that is no id of a work item, a Feature id included, and the
    refusal of `fgraph show` for an id the record holds no work item of.
    """
    chosen = chosen_about_format(format_)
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
