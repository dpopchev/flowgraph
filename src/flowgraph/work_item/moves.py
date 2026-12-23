"""The moves of a work item between its states: started, then completed, while it takes Tasks."""

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from typing import assert_never

from flowgraph.criterion import (
    Answer,
    AnsweredHazard,
    Chosen,
    Criterion,
    Decision,
    Evidence,
    Hazard,
    Reply,
    settled_criterion,
)
from flowgraph.knowledge import KnowledgeLine
from flowgraph.task import (
    Move,
    NotStartedError,
    StartedAlreadyError,
    completed_already,
    completed_tasks,
    make_started_tasks,
)
from flowgraph.work_item.handed import agent_text
from flowgraph.work_item.id import work_item_id_text
from flowgraph.work_item.model import (
    BlockedWorkItem,
    CompletedWorkItem,
    OpenWorkItem,
    RemovedAlreadyError,
    RemovedWorkItem,
    StartedWorkItem,
    WorkItem,
    WorkItemState,
)
from flowgraph.work_item.started import NEVER_STARTED
from flowgraph.work_item.state import state_name, work_item_refusal
from flowgraph.work_item.verification import (
    TAKES,
    NotVerifiableError,
    NoVerification,
    VerifiedAlreadyError,
    make_verification,
)

# The criterion a completion leaves: from the criterion, the decision given and the name of the
# item; raises the refusal of the decision.
Settle = Callable[[Criterion, Decision | None, str], Criterion]


def open_work_item(item: WorkItemState) -> OpenWorkItem:
    """The work item, which still takes Tasks; raises CompletedAlreadyError when it is completed.

    A blocked one takes them too.
    """
    match item:
        case WorkItem() | StartedWorkItem() | BlockedWorkItem():
            return item
        case CompletedWorkItem():
            raise completed_already(work_item_id_text(item.id))
        case RemovedWorkItem():
            raise RemovedAlreadyError(item.id)
        case _ as unreachable:
            assert_never(unreachable)


def started_work_item(item: WorkItemState, on: datetime) -> StartedWorkItem:
    """The work item started on that time, kept to the second, its Tasks still in Backlog.

    Raises NoTaskError when it has no Task, StartedAlreadyError when it is started, naming the
    agent that holds it when one does, BlockedError when it is blocked and CompletedAlreadyError
    when it is completed.
    """
    match item:
        case WorkItem():
            to_the_second = on.replace(microsecond=0)
            return StartedWorkItem(
                item.id,
                item.title,
                item.criterion,
                item.description,
                item.created,
                to_the_second,
                make_started_tasks(item.tasks, work_item_id_text(item.id)),
                item.parent,
                item.complexity,
                item.knowledge,
                item.relations,
                item.about,
                realizes=item.realizes,
                progress=item.progress,
                external_name=item.external_name,
            )
        case StartedWorkItem():
            name = agent_text(item)
            holder = f": {name} holds it" if name else ""
            raise StartedAlreadyError(f"{work_item_id_text(item.id)} is started already{holder}")
        case BlockedWorkItem() | CompletedWorkItem() | RemovedWorkItem():
            raise work_item_refusal(Move.START, item)
        case _ as unreachable:
            assert_never(unreachable)


def completed_work_item(
    item: WorkItemState,
    on: datetime,
    commit: Evidence,
    decision: Decision | None = None,
    settle: Settle = settled_criterion,
    line: KnowledgeLine | None = None,
) -> CompletedWorkItem:
    """The work item completed on that time, kept to the second, in that commit or without one.

    It holds its Tasks completed and removed. A work item that states a hypothesis is completed
    with the decision that answers it, and its yes or no; settle is the rule that leaves the
    criterion, settled by default. Raises NotStartedError when it is in Backlog, OpenTaskError
    naming the Tasks neither completed nor removed, DecisionError when a hypothesis has no
    decision or no answer or another criterion is given a decision, BlockedError when it is
    blocked and CompletedAlreadyError when it is completed. The line, when given, is appended to
    its knowledge. A Risk in Backlog that holds no Task is completed too, as never started:
    it holds no started time, and NotStartedError names the Tasks of one that holds some.
    """
    match item:
        case StartedWorkItem():
            done = completed_tasks(item.tasks, work_item_id_text(item.id))
            return CompletedWorkItem(
                item.id,
                item.title,
                settle(item.criterion, decision, work_item_id_text(item.id)),
                item.description,
                item.created,
                item.started,
                on.replace(microsecond=0),
                commit,
                done,
                item.parent,
                item.complexity,
                item.knowledge if line is None else (*item.knowledge, line),
                item.relations,
                agent=item.agent,
                about=item.about,
                realizes=item.realizes,
                progress=item.progress,
                external_name=item.external_name,
            )
        case WorkItem(criterion=Hazard(), tasks=()):
            return CompletedWorkItem(
                item.id,
                item.title,
                settle(item.criterion, decision, work_item_id_text(item.id)),
                item.description,
                item.created,
                NEVER_STARTED,
                on.replace(microsecond=0),
                commit,
                (),
                item.parent,
                item.complexity,
                item.knowledge if line is None else (*item.knowledge, line),
                item.relations,
                about=item.about,
                realizes=item.realizes,
                progress=item.progress,
                external_name=item.external_name,
            )
        case WorkItem(criterion=Hazard()):
            named = work_item_id_text(item.id)
            if decision is not None:  # an answer that is none of the four is refused here
                settle(item.criterion, decision, named)
            raise NotStartedError(
                f"{named} holds Tasks: only a Risk with no Task is completed from Backlog"
            )
        case WorkItem() | BlockedWorkItem() | CompletedWorkItem() | RemovedWorkItem():
            raise work_item_refusal(Move.COMPLETE, item)
        case _ as unreachable:
            assert_never(unreachable)


def verified_work_item(
    item: WorkItemState, text: str, on: datetime, answer: Reply = Reply.YES
) -> CompletedWorkItem:
    """The completed work item with the answer of its closing, yes by default, the text the run
    printed and the time; it stays completed whatever the answer.

    Raises NotVerifiableError when it is not completed or is a Spike or a Risk,
    VerifiedAlreadyError when it holds an answer already (a second answer is refused, never added
    or replaced) and EmptyPartError when the text is blank.
    """
    named = work_item_id_text(item.id)
    match item:
        case CompletedWorkItem(criterion=Answer() | Chosen()):
            raise NotVerifiableError(f"{named} is a Spike: {TAKES}")
        case CompletedWorkItem(criterion=AnsweredHazard()):
            raise NotVerifiableError(f"{named} is a Risk: {TAKES}")
        case CompletedWorkItem(verified=NoVerification()):
            return replace(item, verified=make_verification(answer, text, on))
        case CompletedWorkItem():
            raise VerifiedAlreadyError(f"{named} is verified already")
        case WorkItem() | StartedWorkItem() | BlockedWorkItem() | RemovedWorkItem():
            raise NotVerifiableError(f"{named} is {state_name(item)}: {TAKES}")
        case _ as unreachable:
            assert_never(unreachable)
