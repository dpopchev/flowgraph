"""A work item and the primitives its file holds: each built from the other, through the moves."""

from collections.abc import Sequence
from dataclasses import replace
from typing import assert_never

from flowgraph.criterion import (
    Answer,
    AnsweredHazard,
    Chosen,
    CriterionError,
    evidence_written,
)
from flowgraph.held import (
    backlog_task,
    criterion_held,
    criterion_primitives,
    decision_held,
    evidence_primitives,
    knowledge_held,
    knowledge_primitives,
    task_held,
    task_primitives,
)
from flowgraph.parent import parent_text, parent_written, realizes_number, realizes_written
from flowgraph.task import make_started_tasks
from flowgraph.work_item.agent import agent_written
from flowgraph.work_item.block import blocked_work_item
from flowgraph.work_item.depends import id_held, relations_held, relations_primitives
from flowgraph.work_item.external_name import held_external_name_or_none
from flowgraph.work_item.handed import agent_text, handed_started_work_item
from flowgraph.work_item.held_file import (
    BlockedItemFile,
    CompletedItemFile,
    HeldItemFile,
    ItemFile,
    RemovedItemFile,
    StartedItemFile,
)
from flowgraph.work_item.held_settle import settled_criterion_as_held
from flowgraph.work_item.id import Kind, parse_work_item_id, work_item_id_text
from flowgraph.work_item.model import (
    BlockedWorkItem,
    CompletedWorkItem,
    RemovedWorkItem,
    StartedWorkItem,
    WorkItem,
    WorkItemState,
    append_task,
    make_work_item,
    progressed_work_item,
)
from flowgraph.work_item.moves import completed_work_item, started_work_item, verified_work_item
from flowgraph.work_item.progress_file import progress_held, progress_primitives
from flowgraph.work_item.removal import removed_work_item, superseded_by_of
from flowgraph.work_item.started import NeverStarted
from flowgraph.work_item.state import state_name
from flowgraph.work_item.verification import NoVerification, Verification


def _verified_primitives(item: CompletedWorkItem) -> dict[str, object]:
    """The answer of the closing as its table, held only once the item has one."""
    match item.verified:
        case Verification() as answer:
            return {
                "verified": {"answer": answer.answer.value, "text": answer.text, "on": answer.on}
            }
        case NoVerification():
            return {}
        case _ as unreachable:
            assert_never(unreachable)


def _agent_primitives(
    item: StartedWorkItem | BlockedWorkItem | CompletedWorkItem,
) -> dict[str, object]:
    """The agent a started, blocked or completed item is handed to, held only when it has one."""
    name = agent_text(item)
    return {"agent": name} if name else {}


def _moves_primitives(item: WorkItemState) -> dict[str, object]:
    """The times and the commit of the moves an item has made, as its file holds them."""
    match item:
        case WorkItem():
            return {}
        case StartedWorkItem():
            return {"started": item.started, **_agent_primitives(item)}
        case BlockedWorkItem():
            block = {"since": item.since, "reason": item.reason, "waiting_on": item.waiting_on}
            return {"started": item.started, **_agent_primitives(item), **block}
        case CompletedWorkItem():
            began = {} if isinstance(item.started, NeverStarted) else {"started": item.started}
            times = {**began, "completed": item.completed}
            return {
                **times,
                **_agent_primitives(item),
                **evidence_primitives(item.commit),
                **_verified_primitives(item),
            }
        case RemovedWorkItem():
            named = superseded_by_of(item)
            superseded = {"superseded_by": named} if named else {}
            return {"removed": item.removed, "reason": item.reason, **superseded}
        case _ as unreachable:
            assert_never(unreachable)


def item_primitives(item: WorkItemState) -> dict[str, object]:
    """The work item as the primitives its file holds.

    A description, a parent, a criterion realized, a commit, tasks and an external name are held
    only when there is one: a work item that stands alone is written without a parent, one
    completed without a commit without one.
    """
    described = {"description": item.description} if item.description else {}
    under = {"parent": parent_text(item.parent)} if parent_text(item.parent) else {}
    number = realizes_number(item.realizes)
    naming = {} if number is None else {"realizes": number}
    tasks = {"tasks": [task_primitives(task) for task in item.tasks]} if item.tasks else {}
    lines = [knowledge_primitives(line) for line in item.knowledge]
    knowledge = {"knowledge": lines} if lines else {}
    noted = [progress_primitives(line) for line in item.progress]
    progress = {"progress": noted} if noted else {}
    about = {"about": list(item.about)} if item.about else {}
    rated = {"complexity": item.complexity} if item.complexity else {}
    external = {} if item.external_name is None else {"external_name": item.external_name}
    return {
        "id": work_item_id_text(item.id),
        **external,
        "state": state_name(item),
        "title": item.title,
        **described,
        **under,
        **naming,
        **about,
        **rated,
        "created": item.created,
        **_moves_primitives(item),
        "criterion": criterion_primitives(item.criterion),
        **tasks,
        **knowledge,
        **progress,
        **relations_primitives(item.relations),
    }


def _verified(done: CompletedWorkItem, held: CompletedItemFile) -> CompletedWorkItem:
    """The completed work item with the answer its file holds, built through verified_work_item.

    Raises CriterionError when a Spike holds one and EmptyPartError when its text is blank.
    """
    if held.verified is None:
        return done
    if isinstance(done.criterion, Answer | Chosen):
        raise CriterionError("a Spike holds no answer of a closing: fgraph verify takes none")
    if isinstance(done.criterion, AnsweredHazard):
        raise CriterionError("a Risk holds no answer of a closing: fgraph verify takes none")
    answer = held.verified
    return verified_work_item(done, answer.text, answer.on, answer.answer)


def item_held(held: HeldItemFile, kind: Kind, kinds: Sequence[Kind] = ()) -> WorkItemState:
    """The work item of that kind a validated file holds, built through its constructors.

    An item and its Tasks past Backlog are built by the moves that took them there, so a file
    holds no state those moves could not reach; a removed one is removed from Backlog, then
    holds each Task as its own moves built it. Raises NoTaskError when a started, blocked or
    completed file holds no Task, TaskInProgressError when it holds more than one started Task,
    CriterionError when it holds the criterion of another kind or a decision before it is
    completed, DecisionError when its completion lacks its decision, WorkItemIdError when it
    depends on an id of none of the kinds, RelationError when on itself, and TaskIdError or
    TaskNotFoundError when a progress line names no Task of it.
    """
    criterion = criterion_held(held.criterion)
    decision = decision_held(held.criterion)
    if decision is not None and not isinstance(held, CompletedItemFile):
        raise CriterionError(f"{kind.article} {kind.noun} holds its decision once it is completed")
    item_id = parse_work_item_id(kind, held.id)
    parent = parent_written(held.parent)
    about = tuple(held.about)
    item = make_work_item(
        item_id,
        held.title,
        criterion,
        held.description,
        held.created,
        parent,
        about=about,
        complexity=held.complexity,
        realizes=realizes_written(held.realizes),
    )
    for task in held.tasks:
        item = append_task(item, backlog_task(task))
    relations = relations_held(item_id, held, (kind, *kinds))
    item = replace(item, knowledge=tuple(knowledge_held(line) for line in held.knowledge))
    for line in held.progress:
        item = progressed_work_item(item, progress_held(line))
    external = held_external_name_or_none(held.external_name)
    item = replace(item, relations=relations, external_name=external)
    match held:
        case ItemFile():
            return item
        case RemovedItemFile():
            superseded_by = (
                id_held(held.superseded_by, (kind, *kinds)) if held.superseded_by else None
            )
            gone = removed_work_item(item, held.reason, held.removed, superseded_by)
            return replace(gone, tasks=tuple(task_held(task) for task in held.tasks))
        case CompletedItemFile(started=None):
            commit = evidence_written(held.commit)
            bare = replace(item, tasks=())  # a Risk closed from Backlog holds its Tasks removed
            done = completed_work_item(
                bare, held.completed, commit, decision, settled_criterion_as_held
            )
            kept = replace(done, tasks=tuple(task_held(task) for task in held.tasks))
            return _verified(kept, held)
        case StartedItemFile() | BlockedItemFile() | CompletedItemFile():
            held_tasks = tuple(task_held(task) for task in held.tasks)
            tasks = make_started_tasks(held_tasks, work_item_id_text(item_id))
            began = held.started
            if began is None:  # the case above took a Risk never started
                raise CriterionError("a completed item holds a started time unless it is a Risk")
            begun = replace(started_work_item(item, began), tasks=tasks)
            begun = handed_started_work_item(begun, agent_written(held.agent))
            match held:
                case BlockedItemFile():
                    return blocked_work_item(begun, held.reason, held.waiting_on, held.since)
                case CompletedItemFile():
                    commit = evidence_written(held.commit)
                    done = completed_work_item(
                        begun, held.completed, commit, decision, settled_criterion_as_held
                    )
                    return _verified(done, held)
                case StartedItemFile():
                    return begun
                case _ as unreachable:
                    assert_never(unreachable)
        case _ as unreachable:
            assert_never(unreachable)
