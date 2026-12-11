"""The external name of a work item: the change function that names it by its counterpart."""

from dataclasses import replace

from flowgraph.work_item.external_name import ExternalName
from flowgraph.work_item.model import WorkItemState


def named_work_item[W: WorkItemState](item: W, name: ExternalName) -> W:
    """The work item, in whatever state, holding the name the tracker gave its counterpart."""
    return replace(item, external_name=name)
