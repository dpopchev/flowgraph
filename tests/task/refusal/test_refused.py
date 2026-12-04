"""The refusal of a block and of an unblock, by the state it is refused in."""

import pytest

from flowgraph.task import (
    BlockedError,
    CompletedAlreadyError,
    NotBlockedError,
    NotStartedError,
    StateName,
    refused,
)

pytestmark = pytest.mark.model

GONE = ValueError("T-0001 is removed already")


def test_block_in_backlog_is_refused_as_not_started() -> None:
    error = refused("block", "backlog", "T-0001", GONE)
    assert (type(error), str(error)) == (NotStartedError, "T-0001 is in Backlog: start it first")


def test_block_when_blocked_is_refused_as_blocked() -> None:
    error = refused("block", "blocked", "T-0001", GONE)
    assert (type(error), str(error)) == (BlockedError, "T-0001 is blocked already")


def test_block_when_completed_is_refused_as_completed() -> None:
    error = refused("block", "completed", "T-0001", GONE)
    assert (type(error), str(error)) == (CompletedAlreadyError, "T-0001 is completed already")


def test_block_when_removed_is_refused_as_its_own() -> None:
    assert refused("block", "removed", "T-0001", GONE) is GONE


@pytest.mark.parametrize("state", ["backlog", "started", "completed", "removed"])
def test_unblock_is_refused_as_not_blocked(state: StateName) -> None:
    error = refused("unblock", state, "T-0001", GONE)
    assert (type(error), str(error)) == (NotBlockedError, "T-0001 is not blocked")


@pytest.mark.parametrize(("move", "state"), [("block", "started"), ("unblock", "blocked")])
def test_a_state_that_takes_the_move_is_no_refusal(move: str, state: StateName) -> None:
    with pytest.raises(LookupError, match=r"takes the move"):
        refused(move, state, "T-0001", GONE)  # type: ignore[arg-type]
