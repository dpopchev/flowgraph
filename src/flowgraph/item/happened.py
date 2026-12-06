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


@dataclass(frozen=True)
class FeatureRemoved:
    """A Feature the write removed for that reason at that time.

    It is begun when it was started or blocked, so a completed work item of it stays.
    """

    feature: FeatureId
    reason: str
    on: datetime
    begun: bool


@dataclass(frozen=True)
class FeatureUnblocked:
    """A Feature the write unblocked, whose next work item the reaction starts."""

    feature: FeatureId


@dataclass(frozen=True)
class ClosingAnsweredNo:
    """A completed work item the write kept the answer no on, as saved.

    It holds the text the run printed and the time of the answer.
    """

    item: CompletedWorkItem
    text: str
    on: datetime


# What a write did that another aggregate reacts to.
Happened = (
    WorkItemCompleted | FeatureStarted | FeatureRemoved | FeatureUnblocked | ClosingAnsweredNo
)
