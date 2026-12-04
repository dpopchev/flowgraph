"""What a write of the record says happened, as plain values one boundary reacts to (F-0032)."""

from dataclasses import dataclass
from datetime import datetime

from flowgraph.parent import FeatureId
from flowgraph.work_item import CompletedWorkItem, WorkItemId
from flowgraph.work_item.agent import Handed


@dataclass(frozen=True)
class WorkItemCompleted:
    """A work item the write completed, as it was saved."""

    item: CompletedWorkItem


@dataclass(frozen=True)
class FeatureStarted:
    """A Feature the write started, and the first work item it starts with.

    The work item starts at that time and is handed to that agent.
    """

    feature: FeatureId
    first: WorkItemId
    on: datetime
    agent: Handed


# What a write did that another aggregate reacts to.
Happened = WorkItemCompleted | FeatureStarted
