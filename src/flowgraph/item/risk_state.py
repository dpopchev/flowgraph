"""The refusal of the complete of a Risk for its own state, said before a commit is asked.

A Risk completed, removed or blocked, and a started one whose Tasks are not all finished, is
refused for that, not for the commit the development needs (B-0207). The Tasks of a started Risk
are read where they are written, in its worktree, as its close reads them, the copy of main being
stale while the worktree holds them.
"""

from flowgraph.store.store import Store
from flowgraph.task import Move, completed_tasks
from flowgraph.work_item import (
    BlockedWorkItem,
    CompletedWorkItem,
    RemovedWorkItem,
    StartedWorkItem,
    WorkItemState,
    work_item_id_text,
)
from flowgraph.work_item.state import work_item_refusal


def check_risk_state(held: WorkItemState, store: Store) -> None:
    """Raise the refusal of the complete of the Risk in the state it is written in.

    Completed already, removed already, blocked (unblock it first), or the Tasks neither
    completed nor removed, as its worktree holds them. A Risk in Backlog and a started one with
    every Task finished pass: the complete goes on and says what it says.
    """
    if isinstance(held, CompletedWorkItem | RemovedWorkItem | BlockedWorkItem):
        raise work_item_refusal(Move.COMPLETE, held)
    if isinstance(held, StartedWorkItem) and store.load_written is not None:
        written = store.load_written(held.id)
        if isinstance(written, BlockedWorkItem):
            raise work_item_refusal(Move.COMPLETE, written)
        if isinstance(written, StartedWorkItem):
            completed_tasks(written.tasks, work_item_id_text(written.id))
