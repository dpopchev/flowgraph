"""What the completion of a Risk asks beyond that of any work item: no commit, a mitigation.

A Risk with no Task is completed from Backlog, so no work of its own stands in a commit; the
answer mitigated is taken once an item it depends on is completed (F-0055#1).
"""

from flowgraph.bug import BUG
from flowgraph.criterion import (
    NO_COMMIT,
    CommitError,
    Decision,
    DecisionError,
    Evidence,
    Hazard,
    RiskAnswer,
)
from flowgraph.knowledge import STANDING, UNMARKED, Mark
from flowgraph.status.rows import held_rows_by_id
from flowgraph.store.store import Store
from flowgraph.story import STORY
from flowgraph.task import CompletedTask, RemovedTask, StateName
from flowgraph.work_item import (
    BlockedWorkItem,
    RemovedWorkItem,
    WorkItemState,
    state_name,
    work_item_id_text,
)


def risk_evidence(named: str, sha: str | None) -> Evidence:
    """The evidence of the completion of the Risk of that name: none, as it holds no Task.

    Raises CommitError when a commit is given, with the development on or off.
    """
    if sha is not None:
        raise CommitError(f"{named} is completed with no commit: a Risk with no Task has no work")
    return NO_COMMIT


def decision_mark(held: WorkItemState, decision: Decision) -> Mark:
    """The mark of the decision line of the item: standing for a Spike and for an accepted Risk.

    The decision of a Risk resolved, mitigated or occurred rules nothing after it, so it has none.
    """
    if isinstance(held.criterion, Hazard) and decision.answer != RiskAnswer.ACCEPTED:
        return UNMARKED
    return STANDING


def check_task_completed(held: WorkItemState) -> None:
    """Raise DecisionError when every Task of the Risk is removed: a removed Task mitigates nothing.

    A Task still open is left to the completion of the item, which refuses it in its own words.
    """
    tasks = held.tasks
    if any(not isinstance(each, (CompletedTask, RemovedTask)) for each in tasks):
        return
    if not any(isinstance(each, CompletedTask) for each in tasks):
        named = work_item_id_text(held.id)
        raise DecisionError(f"{named} has no completed Task: the answer mitigated needs one")


def is_open_risk(held: WorkItemState) -> bool:
    """True when the item is a Risk that its answer may still complete: neither removed nor blocked.

    The answer is checked only for such a Risk, so a refusal of the completion that names its
    state (removed, blocked, completed) is the one said.
    """
    return isinstance(held.criterion, Hazard) and not isinstance(
        held, (RemovedWorkItem, BlockedWorkItem)
    )


def check_mitigated(held: WorkItemState, decision: Decision | None, store: Store) -> None:
    """Raise DecisionError unless an item the Risk depends on is completed, when the decision
    answers mitigated; the other answers and every other item are left alone.

    A removed item or one in any other state is no mitigation; the refusal names each item the
    Risk depends on with its state, or says it depends on none. A Risk that holds Tasks is
    mitigated by them: none of its depends_on is read, and one Task at least is completed.
    """
    if decision is None or not is_open_risk(held):
        return
    if decision.answer != RiskAnswer.MITIGATED:
        return
    if held.tasks:
        check_task_completed(held)
        return
    named = work_item_id_text(held.id)
    states = {
        work_item_id_text(each): str(state_name(store.load_work_item(each)))
        for each in held.relations.depends_on
    }
    if StateName.COMPLETED in states.values():
        return
    waits = ", ".join(f"{item} is {state}" for item, state in states.items())
    why = waits or "it depends on none, amend it with --depends-on ID"
    raise DecisionError(
        f"{named} is completed as mitigated once an item it depends on is completed: {why}"
    )


def check_occurred(held: WorkItemState, decision: Decision | None, store: Store) -> None:
    """Raise DecisionError unless a Bug or a Story filed during the Risk is in the record, when
    the decision answers occurred; the other answers and every other item are left alone.

    A removed Bug or Story counts for nothing, as a removed item does for mitigated; one of any
    other state counts, and a Spike, an Upkeep or a Risk filed during it does not.
    """
    if decision is None or not is_open_risk(held):
        return
    if decision.answer != RiskAnswer.OCCURRED:
        return
    named = work_item_id_text(held.id)
    live = [
        row.id
        for each, row in held_rows_by_id(store).items()
        if row.filed_during == named
        and each.kind in (STORY, BUG)
        and row.state != StateName.REMOVED
    ]
    if live:
        return
    raise DecisionError(
        f"{named} is completed as occurred once a Bug or a Story is filed during it: "
        f"none is, file it with --filed-during {named}"
    )


def check_answer(held: WorkItemState, decision: Decision | None, store: Store) -> None:
    """Raise DecisionError unless what the answer of a Risk asks of the record holds: an item it
    depends on completed for mitigated, a Bug or a Story filed during it for occurred."""
    check_mitigated(held, decision, store)
    check_occurred(held, decision, store)


def check_lands_mitigated(held: WorkItemState, decision: Decision | None) -> None:
    """Raise DecisionError unless a landing of a Risk gives the answer mitigated; others pass.

    The Tasks of the Risk are what mitigates it (F-0055#1 (8)), so no item it depends on is read,
    and one of its Tasks at least is completed.
    """
    if not is_open_risk(held):
        return
    named = work_item_id_text(held.id)
    answer = None if decision is None else decision.answer
    if answer != RiskAnswer.MITIGATED:
        given = f"the answer {answer}" if isinstance(answer, str) else "no answer"
        raise DecisionError(f"{named} lands with the answer mitigated alone, not {given}")
    check_task_completed(held)
