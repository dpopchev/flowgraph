"""A work item of any kind: its states, its Tasks and the lines it keeps.

The kind is a value the id carries, so one set of states and moves serves the Story, the
Upkeep and every kind that shares their Given / When / Then. The kind and the id are in
flowgraph.work_item.id, the moves between the states in flowgraph.work_item.moves, the
names the record writes them by in flowgraph.work_item.state, and the callables that read and
write a work item in flowgraph.work_item.ports. Each state keeps the external name of its
counterpart in the tracker, none before it has one.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime

from flowgraph.criterion import (
    STATES,
    Criterion,
    CriterionError,
    Evidence,
    OpenCriterion,
    said,
)
from flowgraph.knowledge import KnowledgeLine
from flowgraph.parent import NO_CRITERION, STANDALONE, Parent, Realizes, realizes_under
from flowgraph.relation import Relations, make_relations
from flowgraph.task import CompletedTask, RemovedTask, StartedTasks, Task, task_of
from flowgraph.work_item.agent import NO_AGENT, Handed
from flowgraph.work_item.complexity import Complexity
from flowgraph.work_item.errors import RemovedAlreadyError as RemovedAlreadyError
from flowgraph.work_item.errors import WorkItemFileError as WorkItemFileError
from flowgraph.work_item.errors import WorkItemMismatchError as WorkItemMismatchError
from flowgraph.work_item.errors import WorkItemNotFoundError as WorkItemNotFoundError
from flowgraph.work_item.external_name import ExternalName
from flowgraph.work_item.id import NO_SUCCESSOR, Successor, WorkItemId
from flowgraph.work_item.progress import ProgressLine
from flowgraph.work_item.started import Started
from flowgraph.work_item.verification import NO_VERIFICATION, Closing

# The relations of a work item that names none.
NO_RELATIONS: Relations[WorkItemId] = Relations()


@dataclass(frozen=True)
class WorkItem:
    """A work item in Backlog: added, not yet started, with the Tasks written for it so far."""

    id: WorkItemId
    title: str
    criterion: OpenCriterion
    description: str
    created: datetime
    tasks: tuple[Task, ...]
    parent: Parent = STANDALONE
    realizes: Realizes = field(default=NO_CRITERION, kw_only=True)
    complexity: Complexity | None = None
    knowledge: tuple[KnowledgeLine, ...] = ()
    relations: Relations[WorkItemId] = NO_RELATIONS
    about: tuple[str, ...] = ()
    progress: tuple[ProgressLine, ...] = ()
    external_name: ExternalName | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class StartedWorkItem:
    """A work item in InProgress: started with at least one Task, each in any state of its own."""

    id: WorkItemId
    title: str
    criterion: OpenCriterion
    description: str
    created: datetime
    started: datetime
    agent: Handed = field(default=NO_AGENT, kw_only=True)
    tasks: StartedTasks
    parent: Parent = STANDALONE
    realizes: Realizes = field(default=NO_CRITERION, kw_only=True)
    complexity: Complexity | None = None
    knowledge: tuple[KnowledgeLine, ...] = ()
    relations: Relations[WorkItemId] = NO_RELATIONS
    about: tuple[str, ...] = ()
    progress: tuple[ProgressLine, ...] = ()
    external_name: ExternalName | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class BlockedWorkItem:
    """A started work item that cannot go on: its reason, the time since and what it waits on."""

    id: WorkItemId
    title: str
    criterion: OpenCriterion
    description: str
    created: datetime
    started: datetime
    reason: str
    since: datetime
    waiting_on: str
    agent: Handed = field(default=NO_AGENT, kw_only=True)
    tasks: StartedTasks
    parent: Parent = STANDALONE
    realizes: Realizes = field(default=NO_CRITERION, kw_only=True)
    complexity: Complexity | None = None
    knowledge: tuple[KnowledgeLine, ...] = ()
    relations: Relations[WorkItemId] = NO_RELATIONS
    about: tuple[str, ...] = ()
    progress: tuple[ProgressLine, ...] = ()
    external_name: ExternalName | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class CompletedWorkItem:
    """A work item in Completed: each Task completed or removed, its commit on `main` or none.

    It holds the answer of its closing once verified, none before. A Risk completed from Backlog
    holds no Task and was never started.
    """

    id: WorkItemId
    title: str
    criterion: Criterion
    description: str
    created: datetime
    started: Started
    completed: datetime
    agent: Handed = field(default=NO_AGENT, kw_only=True)
    commit: Evidence
    tasks: tuple[CompletedTask | RemovedTask, ...]
    parent: Parent = STANDALONE
    realizes: Realizes = field(default=NO_CRITERION, kw_only=True)
    complexity: Complexity | None = None
    knowledge: tuple[KnowledgeLine, ...] = ()
    relations: Relations[WorkItemId] = NO_RELATIONS
    about: tuple[str, ...] = ()
    verified: Closing = NO_VERIFICATION
    progress: tuple[ProgressLine, ...] = ()
    external_name: ExternalName | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class RemovedWorkItem:
    """A work item in Removed: dropped out of Backlog or of InProgress for a reason.

    Its Tasks in Backlog are kept as written, its completed ones kept, the others removed with
    it. It names the work item that supersedes it when there is one; its reason may then be empty.
    """

    id: WorkItemId
    title: str
    criterion: OpenCriterion
    description: str
    created: datetime
    removed: datetime
    reason: str
    tasks: tuple[Task | CompletedTask | RemovedTask, ...]
    parent: Parent = STANDALONE
    realizes: Realizes = field(default=NO_CRITERION, kw_only=True)
    complexity: Complexity | None = None
    knowledge: tuple[KnowledgeLine, ...] = ()
    relations: Relations[WorkItemId] = NO_RELATIONS
    superseded_by: Successor = NO_SUCCESSOR
    about: tuple[str, ...] = ()
    progress: tuple[ProgressLine, ...] = ()
    external_name: ExternalName | None = field(default=None, kw_only=True)


# A work item that still takes Tasks: in Backlog, started or blocked.
OpenWorkItem = WorkItem | StartedWorkItem | BlockedWorkItem

# A work item in any of its states, as the record keeps it.
WorkItemState = WorkItem | StartedWorkItem | BlockedWorkItem | CompletedWorkItem | RemovedWorkItem


def make_work_item(
    item_id: WorkItemId,
    title: str,
    criterion: OpenCriterion,
    description: str,
    created: datetime,
    parent: Parent = STANDALONE,
    depends_on: Iterable[WorkItemId] = (),
    filed_during: WorkItemId | None = None,
    amends: WorkItemId | None = None,
    about: tuple[str, ...] = (),
    complexity: Complexity | None = None,
    realizes: Realizes = NO_CRITERION,
    external_name: ExternalName | None = None,
) -> WorkItem:
    """A work item in Backlog, its created time kept to the second; it stands alone unless a
    Feature is named as its parent, depends on the work items given, is filed during the one given
    and amends the one given, none by default. It is about the terms given, in order, none by
    default, carries the complexity given, none by default, and realizes the criterion of its
    Feature given, none by default.

    Raises EmptyPartError when the title is blank, CriterionError when the criterion is not of
    the form the kind of the item takes, RelationError when it names itself and RealizesError
    when it names a criterion and stands alone.
    """
    kind = item_id.kind
    if not isinstance(criterion, kind.takes):
        stated = f"{STATES[kind.takes[0]]}, not {STATES[type(criterion)]}"
        raise CriterionError(f"{kind.article} {kind.noun} states {stated}")
    to_the_second = created.replace(microsecond=0)
    titled = said("title", title)
    relations = make_relations(item_id, depends_on, filed_during, amends)
    return WorkItem(
        item_id,
        titled,
        criterion,
        description,
        to_the_second,
        (),
        parent,
        complexity,
        (),
        relations,
        about,
        realizes=realizes_under(realizes, parent),
        external_name=external_name,
    )


def append_task[W: OpenWorkItem](item: W, task: Task) -> W:
    """The work item with the Task written for it, after the Tasks it already has."""
    return replace(item, tasks=(*item.tasks, task))


def noted_work_item[W: WorkItemState](item: W, line: KnowledgeLine) -> W:
    """The work item, in whatever state, with the line after the lines it already keeps."""
    return replace(item, knowledge=(*item.knowledge, line))


def progressed_work_item[W: WorkItemState](item: W, line: ProgressLine) -> W:
    """The work item, in whatever state, with the progress line after those it already keeps.

    A line records, it moves nothing. Raises TaskNotFoundError when the line names a Task the
    work item does not hold.
    """
    if line.task is not None:
        task_of(item.tasks, line.task)
    return replace(item, progress=(*item.progress, line))
