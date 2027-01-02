"""The external name an add or an amend is given: never blank, and held by no other item."""

from flowgraph.item.id import id_spelled
from flowgraph.parent import parse_feature_id
from flowgraph.record.config_file import TrackerName
from flowgraph.record.tracker import no_counterpart
from flowgraph.status import rows_by_id
from flowgraph.store.store import Store
from flowgraph.work_item.amend import NameTakenBack
from flowgraph.work_item.external_name import (
    ExternalName,
    ExternalNameError,
    make_external_name,
)


class ExternalNameHeldError(ValueError):
    """An external name another work item or Feature already holds."""


def external_name_asked(
    text: str | None, store: Store, tracker: TrackerName | None, amended: str | None = None
) -> ExternalName | None:
    """The external name the option writes; None when it is not given, or an amend takes it back.

    Raises ExternalNameError when the text is blank or is no counterpart of the tracker, and
    ExternalNameHeldError, naming the holder, when a work item or a Feature in any bucket holds
    it; amended, the id of the item an amend rewrites, is not counted as a holder.
    """
    if text is None or (amended is not None and text == NameTakenBack.NONE):
        return None
    name = make_external_name(text)
    if (said := no_counterpart(text, tracker)) is not None:
        raise ExternalNameError(said)
    holders = {row.id: row.external_name for row in rows_by_id(store).values()}
    for feature in store.features.find_feature_ids():
        holders[feature] = store.features.load_feature(parse_feature_id(feature)).external_name
    if amended is not None:
        holders.pop(id_spelled(amended), None)
    for holder in sorted(holders, key=lambda id_: (id_[0] != "F", id_)):
        if holders[holder] == name:
            raise ExternalNameHeldError(f"{name} is already the external name of {holder}")
    return name
