"""The close of a Risk that holds Tasks with resolved, accepted or occurred (S-0327).

A Risk is closed with the answer that is true when its event occurs or its cause goes away, its
Tasks not finished: they are removed with a reason that names the close, the completed ones stay,
and the record of main takes the write alone. A started Risk is read where its Tasks are written,
in its worktree, as a remove of it is.
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime

from flowgraph.criterion import (
    NO_COMMIT,
    CommitError,
    CriterionPart,
    Decision,
    DecisionError,
    NoReply,
    RiskAnswer,
    said,
)
from flowgraph.item.commands import MESSAGE, Written
from flowgraph.item.happened import WorkItemCompleted
from flowgraph.item.risk_complete import check_answer, decision_mark
from flowgraph.knowledge import DECISION, KnowledgeLine, Mark, make_knowledge_line
from flowgraph.risk import RISK, is_risk_id
from flowgraph.store.store import Store
from flowgraph.task import CompletedTask, RemovedTask, removed_task
from flowgraph.work_item import (
    BlockedWorkItem,
    CompletedWorkItem,
    StartedWorkItem,
    WorkItem,
    WorkItemState,
    completed_work_item,
    parse_work_item_id,
    state_name,
    work_item_id_text,
)

CLOSES = (RiskAnswer.RESOLVED, RiskAnswer.ACCEPTED, RiskAnswer.OCCURRED)


def risk_closing(item: str, answer: str | None, store: Store) -> bool:
    """True when the complete of that id with that answer is the close of a Risk that holds Tasks.

    It is a Risk in Backlog that holds a Task, or one started or blocked, given an answer other
    than mitigated; a Risk with no Task and the answer mitigated are completed as before.
    """
    if not is_risk_id(item) or answer not in CLOSES:
        return False
    held = store.load_work_item(parse_work_item_id(RISK, item))
    return isinstance(held, StartedWorkItem | BlockedWorkItem) or (
        isinstance(held, WorkItem) and bool(held.tasks)
    )


def decision_line(decision: Decision, when: datetime, mark: Mark) -> KnowledgeLine:
    """The decision line of a Spike or a Risk with that mark, its answer in its text, at when.

    Raises EmptyPartError naming the decision when it is blank.
    """
    spoken = said(CriterionPart.DECISION, decision.text)
    text = (
        spoken if isinstance(decision.answer, NoReply) else f"{spoken} (answer {decision.answer})"
    )
    return make_knowledge_line(DECISION, text, when, decision.about, decision.governs, mark)


def _closed(held: WorkItemState, decision: Decision, when: datetime) -> CompletedWorkItem:
    """The Risk completed with no commit, each Task not finished removed for the close.

    A Risk in Backlog is completed as one with no Task, its Tasks all removed after; a blocked
    one is refused by the completion as blocked.
    """
    if not isinstance(held, WorkItem | StartedWorkItem | BlockedWorkItem):
        raise DecisionError(f"{work_item_id_text(held.id)} is {state_name(held)}: not open")
    named = work_item_id_text(held.id)
    reason = f"{named} is closed as {decision.answer}"
    tasks = tuple(
        task if isinstance(task, CompletedTask | RemovedTask) else removed_task(task, reason, when)
        for task in held.tasks
    )
    line = decision_line(decision, when, decision_mark(held, decision))
    if isinstance(held, WorkItem):
        bare = completed_work_item(replace(held, tasks=()), when, NO_COMMIT, decision, line=line)
        return replace(bare, tasks=tasks)
    return completed_work_item(replace(held, tasks=tasks), when, NO_COMMIT, decision, line=line)


def close_risk(
    item: str, sha: str | None, store: Store, now: Callable[[], datetime], decision: Decision | None
) -> Written:
    """Close the Risk of that id with the answer of the decision; what the write says.

    The Risk is read where its Tasks are written. Raises CommitError when a commit is given,
    DecisionError for no decision, the refusal of check_answer, or the refusal of the complete
    (blocked, completed); nothing is saved.
    """
    named = item
    if sha is not None:
        raise CommitError(f"{named} is closed with no commit: its unfinished Tasks are removed")
    if decision is None:
        raise DecisionError(f"{named} is closed with --decision TEXT and --answer WORD")
    held = (store.load_written or store.load_work_item)(parse_work_item_id(RISK, item))
    check_answer(held, decision, store)
    done = _closed(held, decision, now())
    store.save_work_item(done)
    text = f"completed {named}\n"
    return Written(text, MESSAGE.format(f"complete {named}"), happened=(WorkItemCompleted(done),))
