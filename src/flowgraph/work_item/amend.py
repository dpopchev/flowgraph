"""The amendment of a work item: its wording rewritten, part by part.

One in Backlog is amended as it is; a started or blocked one with its deviation, kept on it;
a completed one takes its terms and its external name, a removed one its external name, and no
other part.
It is not a move: the state of the work item stays, and so do its id, its Tasks and its place.
Its parent is a part too: the Feature it is under, or standing alone.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import assert_never

from flowgraph.criterion import Hazard, said
from flowgraph.knowledge import KnowledgeLine
from flowgraph.parent import NO_CRITERION, Parent, Realizes, realizes_under
from flowgraph.relation import with_depends_on
from flowgraph.task import StartedAlreadyError, StateName, TaskPart, completed_already
from flowgraph.work_item.amend_criterion import (
    NoSuchPartError,
    amended_criterion,
    kept,
    listed,
)
from flowgraph.work_item.complexity import Complexity
from flowgraph.work_item.external_name import ExternalName
from flowgraph.work_item.id import WorkItemId, work_item_id_text
from flowgraph.work_item.model import (
    BlockedWorkItem,
    CompletedWorkItem,
    OpenWorkItem,
    RemovedAlreadyError,
    RemovedWorkItem,
    StartedWorkItem,
    WorkItem,
    WorkItemState,
    noted_work_item,
)


class NameTakenBack(StrEnum):
    """The external name of an amend that takes the one held away."""

    NONE = "none"


# The external name an amend gives: a new one, or none to take the one held away.
AmendedName = ExternalName | NameTakenBack


def amended_name(held: ExternalName | None, asked: AmendedName | None) -> ExternalName | None:
    """The external name held after the amend: the one held where it names none."""
    match asked:
        case None:
            return held
        case NameTakenBack():
            return None
        case _:
            return asked


@dataclass(frozen=True)
class Amendment:
    """The parts of a work item to rewrite: each its new text, or None where it stays as it was.

    The parts of the criterion are those of every form; a work item takes the ones it states.
    Its parent is the Feature to put it under, or standing alone. The work items it depends on
    replace those it had; none given takes them all away. The terms it is about replace those it
    had too, none given as well. The complexity given replaces the one it had; none given keeps it.
    The criterion it realizes given replaces the one it had, NO_CRITERION takes it away and none
    given keeps it, unless the parent changes, which drops it. The output, the check and the
    guard are the parts of a Task, which fgraph amend takes too; a work item refuses them.
    The external name given replaces the one it had, NameTakenBack.NONE takes it away and none
    given keeps it.
    """

    title: str | None = None
    description: str | None = None
    guard: bool | None = None
    given: str | None = None
    when: str | None = None
    then: str | None = None
    invariants: tuple[str, ...] | None = None
    cases: tuple[tuple[str, str], ...] | None = None
    observed: str | None = None
    expected: str | None = None
    steps: str | None = None
    seen_on: str | None = None
    hypothesis: str | None = None
    options: tuple[str, ...] | None = None
    measures: tuple[str, ...] | None = None
    test: str | None = None
    trigger: str | None = None
    impact: str | None = None
    response: str | None = None
    parent: Parent | None = None
    depends_on: tuple[WorkItemId, ...] | None = None
    about: tuple[str, ...] | None = None
    complexity: Complexity | None = None
    realizes: Realizes | None = None
    output: str | None = None
    check: str | None = None
    external_name: AmendedName | None = None


# Check the move of the work item of that id from the parent it had to the one an amend names;
# raises the refusal of the Feature that does not take it.
CheckMove = Callable[[WorkItemId, Parent, Parent], None]

# Check that the Feature has the criterion named; raises RealizesError naming the Feature and
# the count of its criteria.
CheckRealizes = Callable[[Parent, Realizes], None]

# Check that the Feature the started or blocked work item of that id, in that state, is under
# has the criteria main holds; raises RealizesError naming fgraph sync.
CheckSynced = Callable[[WorkItemId, StateName, Parent], None]


# The parts of an amendment that only a Task states.
TASK_PARTS = (TaskPart.OUTPUT, TaskPart.CHECK, TaskPart.GUARD)


class NoPartError(ValueError):
    """An amendment that names no part of the work item to rewrite."""


class DeviationError(ValueError):
    """An amend of a started item without its deviation, or of one in Backlog with one."""


def check_deviation(named: str, started: bool, deviation: KnowledgeLine | None) -> None:
    """Raise DeviationError unless a started item has its deviation and one in Backlog has none."""
    if started and deviation is None:
        needed = "amend it with --deviation TEXT, what changes in what it was agreed to do"
        raise DeviationError(f"{named} is started: {needed}")
    if not started and deviation is not None:
        none = "it has no agreed plan to deviate from -- amend it without --deviation"
        raise DeviationError(f"{named} is in Backlog: {none}")


def _check_task_parts(named: str, amendment: Amendment) -> None:
    """Raise NoSuchPartError when the amendment names a part that only a Task states."""
    given = tuple(part for part in TASK_PARTS if getattr(amendment, part) is not None)
    if given:
        raise NoSuchPartError(f"{named} has no {listed(given)}: only a Task states them")


def _check_risk_parts(named: str, item: OpenWorkItem, amendment: Amendment) -> None:
    """Raise NoSuchPartError when the amendment gives a Risk the criterion it realizes."""
    if isinstance(item.criterion, Hazard) and amendment.realizes is not None:
        raise NoSuchPartError(f"{named} has no realizes: a Risk realizes no criterion")


def _amended_started(
    item: StartedWorkItem | BlockedWorkItem, amendment: Amendment, deviation: KnowledgeLine | None
) -> StartedWorkItem | BlockedWorkItem:
    """The started or blocked work item with its title, description, criterion, realizes, terms and
    external name.

    The deviation is kept after the lines it had; its state, times, agent, block and Tasks stay.
    Raises the refusals of amended_work_item for a started item.
    """
    named = work_item_id_text(item.id)
    backlog_alone = (amendment.complexity, amendment.parent, amendment.depends_on)
    if any(part is not None for part in backlog_alone):
        alone = "its complexity, its parent and what it depends on are amended in Backlog alone"
        raise StartedAlreadyError(f"{named} is started: {alone}")
    _check_task_parts(named, amendment)
    _check_risk_parts(named, item, amendment)
    check_deviation(named, True, deviation)
    if deviation is None or amendment == Amendment():
        raise NoPartError(f"amend rewrites no part of {named}: name one")
    amended = replace(
        item,
        title=said("title", kept(amendment.title, item.title)),
        criterion=amended_criterion(named, item.criterion, amendment),
        realizes=realizes_under(kept(amendment.realizes, item.realizes), item.parent),
        description=kept(amendment.description, item.description),
        about=kept(amendment.about, item.about),
        external_name=amended_name(item.external_name, amendment.external_name),
    )
    return noted_work_item(amended, deviation)


def _amended_completed(
    item: CompletedWorkItem, amendment: Amendment, deviation: KnowledgeLine | None
) -> CompletedWorkItem:
    """The completed work item with its terms and external name replaced, the rest as it was.

    Raises CompletedAlreadyError unless the amendment names one of them or both and nothing else,
    with no deviation.
    """
    about, name = amendment.about, amendment.external_name
    alone = amendment == Amendment(about=about, external_name=name)
    if amendment == Amendment() or not alone or deviation is not None:
        raise completed_already(work_item_id_text(item.id))
    return replace(
        item,
        about=kept(about, item.about),
        external_name=amended_name(item.external_name, name),
    )


def _amended_removed(
    item: RemovedWorkItem, amendment: Amendment, deviation: KnowledgeLine | None
) -> RemovedWorkItem:
    """The removed work item with its external name replaced, every other part as it was.

    Raises RemovedAlreadyError unless the amendment names the external name alone, with no
    deviation.
    """
    name = amendment.external_name
    if name is None or amendment != Amendment(external_name=name) or deviation is not None:
        raise RemovedAlreadyError(item.id)
    return replace(item, external_name=amended_name(item.external_name, name))


def amended_work_item(
    item: WorkItemState, amendment: Amendment, deviation: KnowledgeLine | None = None
) -> OpenWorkItem | CompletedWorkItem | RemovedWorkItem:
    """The work item with the parts the amendment names rewritten, the rest as it was.

    One in Backlog is amended without a deviation; a started or blocked one with its deviation,
    kept on it after the lines it had, and its title, description, criterion, realizes, terms and
    external name alone; a completed one without a deviation, its terms and external name alone; a
    removed one without a deviation, its external name alone.
    Raises NoPartError when it names none, NoSuchPartError when it names a part the criterion of
    the item does not have or a part of a Task, EmptyPartError when its title or a part of its
    criterion is blank, RelationError when it makes the item depend on itself, RealizesError when
    it names a criterion for an item standing alone, DeviationError when a started item has none
    or one in Backlog has one, StartedAlreadyError when a started item is given a complexity, a
    parent or what it depends on, CompletedAlreadyError when it is completed and the amendment
    is not of its terms and external name alone or has a deviation, and RemovedAlreadyError when
    it is removed and the amendment is not of its external name alone or has a deviation.
    """
    named = work_item_id_text(item.id)
    match item:
        case WorkItem():
            check_deviation(named, False, deviation)
            _check_task_parts(named, amendment)
            _check_risk_parts(named, item, amendment)
            if amendment == Amendment():
                raise NoPartError(f"amend rewrites no part of {named}: name one")
            criterion = amended_criterion(named, item.criterion, amendment)
            title = said("title", kept(amendment.title, item.title))
            description = kept(amendment.description, item.description)
            parent = kept(amendment.parent, item.parent)
            held = item.realizes if parent == item.parent else NO_CRITERION
            realizes = realizes_under(kept(amendment.realizes, held), parent)
            about = kept(amendment.about, item.about)
            complexity = kept(amendment.complexity, item.complexity)
            relations = item.relations
            if amendment.depends_on is not None:
                relations = with_depends_on(relations, item.id, amendment.depends_on)
            return replace(
                item,
                title=title,
                criterion=criterion,
                description=description,
                parent=parent,
                realizes=realizes,
                relations=relations,
                about=about,
                complexity=complexity,
                external_name=amended_name(item.external_name, amendment.external_name),
            )
        case StartedWorkItem() | BlockedWorkItem():
            return _amended_started(item, amendment, deviation)
        case CompletedWorkItem():
            return _amended_completed(item, amendment, deviation)
        case RemovedWorkItem():
            return _amended_removed(item, amendment, deviation)
        case _ as unreachable:
            assert_never(unreachable)
