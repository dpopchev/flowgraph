"""The five states of a Task against its five moves: each cell its next state or line."""

import re
from collections.abc import Callable
from datetime import UTC, datetime
from itertools import product

import pytest

from flowgraph.criterion import make_commit
from flowgraph.parser.refusals import REFUSED
from flowgraph.task import (
    BlockedTask,
    CompletedTask,
    RemovedTask,
    StartedTask,
    TaskState,
    blocked_task,
    completed_task,
    make_task,
    make_task_id,
    removed_task,
    started_task,
    unblocked_task,
)

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, tzinfo=UTC)
ON = datetime(2026, 1, 2, 9, 0, 0, tzinfo=UTC)
DONE = datetime(2026, 1, 3, 9, 0, 0, tzinfo=UTC)
COMMIT = make_commit("abc1234")
TASK = make_task(make_task_id(1), "a task", "an output", "", CREATED)
BEGUN = started_task(TASK, ON)
STATES: dict[str, TaskState] = {
    "backlog": TASK,
    "started": BEGUN,
    "blocked": blocked_task(BEGUN, "a reason", "someone", ON),
    "completed": completed_task(BEGUN, DONE, COMMIT),
    "removed": removed_task(TASK, "a reason", ON),
}
MOVES: dict[str, Callable[[TaskState], object]] = {
    "start": lambda s: started_task(s, ON),
    "block": lambda s: blocked_task(s, "a reason", "someone", ON),
    "unblock": lambda s: unblocked_task(s),
    "complete": lambda s: completed_task(s, DONE, COMMIT),
    "remove": lambda s: removed_task(s, "a reason", ON),
}
TABLE: dict[tuple[str, str], type[object] | str] = {
    ("backlog", "start"): StartedTask,
    ("backlog", "block"): "T-0001 is in Backlog: start it first",
    ("backlog", "unblock"): "T-0001 is not blocked",
    ("backlog", "complete"): "T-0001 is in Backlog: start it first",
    ("backlog", "remove"): RemovedTask,
    ("started", "start"): "T-0001 is started already",
    ("started", "block"): BlockedTask,
    ("started", "unblock"): "T-0001 is not blocked",
    ("started", "complete"): CompletedTask,
    ("started", "remove"): RemovedTask,
    ("blocked", "start"): "T-0001 is blocked: unblock it first",
    ("blocked", "block"): "T-0001 is blocked already",
    ("blocked", "unblock"): StartedTask,
    ("blocked", "complete"): "T-0001 is blocked: unblock it first",
    ("blocked", "remove"): RemovedTask,
    ("completed", "start"): "T-0001 is completed already",
    ("completed", "block"): "T-0001 is completed already",
    ("completed", "unblock"): "T-0001 is not blocked",
    ("completed", "complete"): "T-0001 is completed already",
    ("completed", "remove"): "T-0001 is completed already",
    ("removed", "start"): "T-0001 is removed already",
    ("removed", "block"): "T-0001 is removed already",
    ("removed", "unblock"): "T-0001 is not blocked",
    ("removed", "complete"): "T-0001 is removed already",
    ("removed", "remove"): "T-0001 is removed already",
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
