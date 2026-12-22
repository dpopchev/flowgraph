"""The views of a Feature: its detail, its row in a list and the bucket a list shows it in.

Every bucket but those its own state gives is derived from the states of its work items, as the
record writes them.
"""

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, field
from typing import assert_never

from flowgraph.feature.state import (
    BlockedFeature,
    CompletedFeature,
    Feature,
    FeatureState,
    RemovedFeature,
    StartedFeature,
    block_of,
    commit_sha,
    removal_reason,
)
from flowgraph.knowledge import KnowledgeRow, knowledge_row
from flowgraph.parent import feature_id_text
from flowgraph.record.listing import Bucket
from flowgraph.task import StateName
from flowgraph.work_item import WorkItemRow

# The states of a work item that leave nothing more to do on it.
DONE = frozenset({StateName.COMPLETED, StateName.REMOVED})

# The states of a work item that say work on it has begun.
BEGUN = frozenset({StateName.STARTED, StateName.BLOCKED, StateName.COMPLETED})


@dataclass
class FeatureDetail:
    """One Feature as plain data, as a view reads it from the record; a commit once it has one.

    Its reason and what it waits on while it is blocked; its reason alone once it is removed;
    both empty otherwise. Its external name is none before it has one.
    """

    id: str
    title: str
    description: str
    criteria: list[str]
    commit: str = ""
    reason: str = ""
    waiting_on: str = ""
    knowledge: list[KnowledgeRow] = field(default_factory=list[KnowledgeRow])
    about: list[str] = field(default_factory=list[str])
    external_name: str | None = None


@dataclass
class FeatureRow:
    """One Feature as a line of a list reads it: its id, its title and its bucket.

    Its progress is the work items completed of those it holds; a removed one is not held. Its
    started work items are the rows a list writes under it, in the order given. Its commit is
    the one it was completed in, empty while it has none; what it waits on while it is blocked;
    its reason the one it was removed for, empty unless it is removed; its block reason the one
    it was blocked for, empty unless it is blocked; the ids its first work item in Backlog waits
    for, set by the view that lists the Backlog; it is the next to start when it is the first line
    of the Backlog its start would take, set there too. Its work items are every one under it, in
    any state, in the order `fgraph show` of it lists them, set by that view. It is started when
    the Feature is in the state started, which its bucket cannot tell from a Feature never
    started whose work items were started.
    """

    id: str
    title: str
    bucket: str
    completed: int
    held: int
    started: list[WorkItemRow] = field(default_factory=list[WorkItemRow], kw_only=True)
    work_items: list[WorkItemRow] = field(default_factory=list[WorkItemRow], kw_only=True)
    commit: str = field(default="", kw_only=True)
    waiting_on: str = field(default="", kw_only=True)
    reason: str = field(default="", kw_only=True)
    block_reason: str = field(default="", kw_only=True)
    waits_for: list[str] = field(default_factory=list[str], kw_only=True)
    next_to_start: bool = field(default=False, kw_only=True)
    is_started: bool = field(default=False, kw_only=True)


@dataclass
class CriterionRow:
    """One criterion of a Feature as a view reads it: its number from 1, its text, its work items.

    The ids of the work items that realize it, in the order given, and whether it is met. A
    removed work item is not held, as the progress of a Feature counts; met reads the state
    completed alone, so a completed work item verified no still meets it.
    """

    number: int
    text: str
    realized_by: list[str]
    met: bool


def feature_detail(feature: FeatureState) -> FeatureDetail:
    """The Feature as the plain data a view reads."""
    reason, waiting_on = block_of(feature)
    return FeatureDetail(
        feature_id_text(feature.id),
        feature.title,
        feature.description,
        list(feature.criteria),
        commit_sha(feature),
        reason or removal_reason(feature),
        waiting_on,
        [knowledge_row(line) for line in feature.knowledge],
        list(feature.about),
        feature.external_name,
    )


def criteria_rows(criteria: Sequence[str], rows: Iterable[WorkItemRow]) -> list[CriterionRow]:
    """The criteria of a Feature as rows, each with the work items under it that realize it.

    A row that realizes no number, or one the criteria do not have, is on no criterion.
    """
    held = [row for row in rows if row.realizes is not None and row.state != StateName.REMOVED]
    return [
        CriterionRow(
            number,
            text,
            [row.id for row in held if row.realizes == number],
            any(row.realizes == number and row.state == StateName.COMPLETED for row in held),
        )
        for number, text in enumerate(criteria, 1)
    ]


def bucket_of(states: Collection[str]) -> str:
    """The bucket of a Feature, derived from the states of its work items as the record writes them.

    Completed when each is completed or removed; InProgress once one is started or completed
    while another is not; Backlog otherwise, as with no work item.
    """
    if states and all(state in DONE for state in states):
        return Bucket.COMPLETED.value
    if any(state in BEGUN for state in states):
        return Bucket.IN_PROGRESS.value
    return Bucket.BACKLOG.value


def feature_bucket(feature: FeatureState, states: Collection[str]) -> str:
    """The bucket a list shows the Feature in, given the states of its work items.

    A started Feature is in InProgress, blocked or not, a completed one in Completed and a
    removed one in Removed, each by its own state: only the completion of its last work item
    completes a started Feature, so one whose work items are all completed or removed stays in
    InProgress. Every bucket of a Feature never started stays derived, as that of one whose work
    items were started before a Feature had a state.
    """
    match feature:
        case Feature():
            return bucket_of(states)
        case StartedFeature() | BlockedFeature():
            return Bucket.IN_PROGRESS.value
        case CompletedFeature():
            return Bucket.COMPLETED.value
        case RemovedFeature():
            return Bucket.REMOVED.value
        case _ as unreachable:
            assert_never(unreachable)


def feature_row(feature: FeatureState, states: Collection[str]) -> FeatureRow:
    """The Feature as the row a list reads, in its bucket over the states of its work items.

    Its work items completed and held are counted from the same states, as the record writes them.
    """
    completed = sum(state == StateName.COMPLETED for state in states)
    held = sum(state != StateName.REMOVED for state in states)
    return FeatureRow(
        feature_id_text(feature.id),
        feature.title,
        feature_bucket(feature, states),
        completed,
        held,
        commit=commit_sha(feature),
        waiting_on=block_of(feature)[1],
        reason=removal_reason(feature),
        block_reason=block_of(feature)[0],
        is_started=isinstance(feature, StartedFeature),
    )
