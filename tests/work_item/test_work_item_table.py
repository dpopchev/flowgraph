"""The five states of a work item against its seven moves: each cell its next state or line."""

import re
from collections.abc import Callable
from datetime import UTC, datetime
from itertools import product

import pytest

from flowgraph.criterion import make_commit, make_scenario
from flowgraph.parser.refusals import REFUSED
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    BlockedWorkItem,
    CompletedWorkItem,
    RemovedWorkItem,
    StartedWorkItem,
    WorkItemState,
    append_task,
    blocked_work_item,
    completed_work_item,
    make_kind,
    make_work_item,
    make_work_item_id,
    removed_work_item,
    started_work_item,
    unblocked_work_item,
    verified_work_item,
    with_completed_task,
    with_started_task,
)
from flowgraph.work_item.agent import make_agent
from flowgraph.work_item.handed import handed_work_item

pytestmark = pytest.mark.model

CHORE = make_kind("Chore", "a", "CH")
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ON = datetime(2026, 1, 2, 9, 0, 0, tzinfo=UTC)
DONE = datetime(2026, 1, 3, 17, 45, 10, tzinfo=UTC)
COMMIT = make_commit("abc1234")
TASK = make_task(make_task_id(1), "a task title", "an output", "", CREATED)
SCENARIO = make_scenario("a", "b", "c")
BARE = make_work_item(make_work_item_id(CHORE, 1), "a title", SCENARIO, "", CREATED)
ITEM = append_task(BARE, TASK)
FINISHED = with_completed_task(
    with_started_task(started_work_item(ITEM, ON), make_task_id(1), ON),
    make_task_id(1),
    DONE,
    COMMIT,
)
STATES: dict[str, WorkItemState] = {
    "backlog": ITEM,
    "started": FINISHED,
    "blocked": blocked_work_item(FINISHED, "a reason", "someone", ON),
    "completed": completed_work_item(FINISHED, DONE, COMMIT),
    "removed": removed_work_item(ITEM, "a reason", ON),
}
MOVES: dict[str, Callable[[WorkItemState], object]] = {
    "start": lambda s: started_work_item(s, ON),
    "block": lambda s: blocked_work_item(s, "a reason", "someone", ON),
    "unblock": lambda s: unblocked_work_item(s),
    "complete": lambda s: completed_work_item(s, DONE, COMMIT),
    "remove": lambda s: removed_work_item(s, "a reason", ON),
    "hand": lambda s: handed_work_item(s, make_agent("sonnet-a1")),
    "verify": lambda s: verified_work_item(s, "make check: all checks passed", DONE),
}
NOT_VERIFIABLE = "is {}: fgraph verify takes a completed Story, Bug or Upkeep"
TABLE: dict[tuple[str, str], type[object] | str] = {
    ("backlog", "start"): StartedWorkItem,
    ("backlog", "block"): "CH-0001 is in Backlog: start it first",
    ("backlog", "unblock"): "CH-0001 is not blocked",
    ("backlog", "complete"): "CH-0001 is in Backlog: start it first",
    ("backlog", "remove"): RemovedWorkItem,
    ("backlog", "hand"): "CH-0001 is in Backlog: its start names the agent with --agent",
    ("backlog", "verify"): "CH-0001 " + NOT_VERIFIABLE.format("backlog"),
    ("started", "start"): "CH-0001 is started already",
    ("started", "block"): BlockedWorkItem,
    ("started", "unblock"): "CH-0001 is not blocked",
    ("started", "complete"): CompletedWorkItem,
    ("started", "remove"): RemovedWorkItem,
    ("started", "hand"): StartedWorkItem,
    ("started", "verify"): "CH-0001 " + NOT_VERIFIABLE.format("started"),
    ("blocked", "start"): "CH-0001 is blocked: unblock it first",
    ("blocked", "block"): "CH-0001 is blocked already",
    ("blocked", "unblock"): StartedWorkItem,
    ("blocked", "complete"): "CH-0001 is blocked: unblock it first",
    ("blocked", "remove"): RemovedWorkItem,
    ("blocked", "hand"): "CH-0001 is blocked: unblock it first",
    ("blocked", "verify"): "CH-0001 " + NOT_VERIFIABLE.format("blocked"),
    ("completed", "start"): "CH-0001 is completed already",
    ("completed", "block"): "CH-0001 is completed already",
    ("completed", "unblock"): "CH-0001 is not blocked",
    ("completed", "complete"): "CH-0001 is completed already",
    ("completed", "remove"): "CH-0001 is completed already",
    ("completed", "hand"): "CH-0001 is completed already",
    ("completed", "verify"): CompletedWorkItem,
    ("removed", "start"): "CH-0001 is removed already",
    ("removed", "block"): "CH-0001 is removed already",
    ("removed", "unblock"): "CH-0001 is not blocked",
    ("removed", "complete"): "CH-0001 is removed already",
    ("removed", "remove"): "CH-0001 is removed already",
    ("removed", "hand"): "CH-0001 is removed already",
    ("removed", "verify"): "CH-0001 " + NOT_VERIFIABLE.format("removed"),
}
NEXT = [(cell, want) for cell, want in TABLE.items() if isinstance(want, type)]
LINES = [(cell, want) for cell, want in TABLE.items() if isinstance(want, str)]


def test_the_table_holds_every_state_against_every_move() -> None:
    assert sorted(TABLE) == sorted(product(STATES, MOVES))


@pytest.mark.parametrize(("cell", "want"), NEXT, ids=[f"{s}-{m}" for (s, m), _ in NEXT])
def test_a_move_the_table_gives_its_next_state(cell: tuple[str, str], want: type[object]) -> None:
    state, move = cell
    assert type(MOVES[move](STATES[state])) is want


@pytest.mark.parametrize(("cell", "line"), LINES, ids=[f"{s}-{m}" for (s, m), _ in LINES])
def test_a_move_the_table_refuses_raises_its_one_line(cell: tuple[str, str], line: str) -> None:
    state, move = cell
    with pytest.raises(REFUSED, match=f"^{re.escape(line)}$"):
        MOVES[move](STATES[state])
