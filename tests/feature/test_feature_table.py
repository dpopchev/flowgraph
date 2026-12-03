"""The five states of a Feature against its five moves: each cell its next state or line."""

import re
from collections.abc import Callable
from datetime import UTC, datetime
from itertools import product

import pytest

from flowgraph.criterion import make_commit
from flowgraph.feature import (
    BlockedFeature,
    CompletedFeature,
    FeatureState,
    RemovedFeature,
    StartedFeature,
    blocked_feature,
    completed_feature,
    make_feature,
    removed_feature,
    started_feature,
    unblocked_feature,
)
from flowgraph.parent import make_feature_id
from flowgraph.parser.refusals import REFUSED

pytestmark = pytest.mark.model

CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ON = datetime(2026, 1, 2, 8, 0, 0, tzinfo=UTC)
DONE = datetime(2026, 1, 4, 10, 0, 0, tzinfo=UTC)
COMMIT = make_commit("abc1234")
FEATURE = make_feature(make_feature_id(1), "a title", ["a criterion"], "why", CREATED)
STARTED = started_feature(FEATURE, ON)
STATES: dict[str, FeatureState] = {
    "backlog": FEATURE,
    "started": STARTED,
    "blocked": blocked_feature(STARTED, "a reason", "someone", ON),
    "completed": completed_feature(STARTED, DONE, COMMIT),
    "removed": removed_feature(FEATURE, "a reason", ON),
}
MOVES: dict[str, Callable[[FeatureState], object]] = {
    "start": lambda s: started_feature(s, ON),
    "block": lambda s: blocked_feature(s, "a reason", "someone", ON),
    "unblock": lambda s: unblocked_feature(s),
    "complete": lambda s: completed_feature(s, DONE, COMMIT),
    "remove": lambda s: removed_feature(s, "a reason", ON),
}
TABLE: dict[tuple[str, str], type[object] | str] = {
    ("backlog", "start"): StartedFeature,
    ("backlog", "block"): "F-0001 is in Backlog: start it first",
    ("backlog", "unblock"): "F-0001 is not blocked",
    ("backlog", "complete"): "F-0001 is in Backlog: start it first",
    ("backlog", "remove"): RemovedFeature,
    ("started", "start"): "F-0001 is started already",
    ("started", "block"): BlockedFeature,
    ("started", "unblock"): "F-0001 is not blocked",
    ("started", "complete"): CompletedFeature,
    ("started", "remove"): RemovedFeature,
    ("blocked", "start"): "F-0001 is blocked: unblock it first",
    ("blocked", "block"): "F-0001 is blocked already",
    ("blocked", "unblock"): StartedFeature,
    ("blocked", "complete"): CompletedFeature,
    ("blocked", "remove"): RemovedFeature,
    ("completed", "start"): "F-0001 is completed already",
    ("completed", "block"): "F-0001 is completed already",
    ("completed", "unblock"): "F-0001 is not blocked",
    ("completed", "complete"): "F-0001 is completed already",
    ("completed", "remove"): "F-0001 is completed already",
    ("removed", "start"): "F-0001 is removed already",
    ("removed", "block"): "F-0001 is removed already",
    ("removed", "unblock"): "F-0001 is not blocked",
    ("removed", "complete"): "F-0001 is removed already",
    ("removed", "remove"): "F-0001 is removed already",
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
