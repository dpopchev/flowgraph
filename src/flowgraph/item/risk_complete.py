"""What the completion of a Risk asks beyond that of any work item: no commit, a mitigation.

A Risk with no Task is completed from Backlog, so no work of its own stands in a commit; the
answer mitigated is taken once an item it depends on is completed (F-0055#1).
"""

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
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemState, state_name, work_item_id_text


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


def check_mitigated(held: WorkItemState, decision: Decision | None, store: Store) -> None:
    """Raise DecisionError unless an item the Risk depends on is completed, when the decision
    answers mitigated; the other answers and every other item are left alone.

    A removed item or one in any other state is no mitigation; the refusal names each item the
    Risk depends on with its state, or says it depends on none.
    """
    if decision is None or not isinstance(held.criterion, Hazard):
        return
    if decision.answer != RiskAnswer.MITIGATED:
        return
    named = work_item_id_text(held.id)
    states = {
        work_item_id_text(each): str(state_name(store.load_work_item(each)))
        for each in held.relations.depends_on
    }
    if "completed" in states.values():
        return
    waits = ", ".join(f"{item} is {state}" for item, state in states.items())
    why = waits or "it depends on none, amend it with --depends-on ID"
    raise DecisionError(
        f"{named} is completed as mitigated once an item it depends on is completed: {why}"
    )
