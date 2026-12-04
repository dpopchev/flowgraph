"""What a write of the record says happened, as plain values one boundary reacts to (F-0032)."""

from dataclasses import dataclass

from flowgraph.work_item import CompletedWorkItem


@dataclass(frozen=True)
class WorkItemCompleted:
    """A work item the write completed, as it was saved."""

    item: CompletedWorkItem


# What a write did that another aggregate reacts to.
Happened = WorkItemCompleted
