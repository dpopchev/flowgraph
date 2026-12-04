"""The refusal of a start, block, unblock, complete and remove, by the state it is refused in."""

import pytest

from flowgraph.task import (
    BlockedError,
    CompletedAlreadyError,
    NotBlockedError,
    NotStartedError,
    StartedAlreadyError,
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


def test_start_when_started_is_refused_as_started_already() -> None:
    error = refused("start", "started", "T-0001", GONE)
    assert (type(error), str(error)) == (StartedAlreadyError, "T-0001 is started already")


@pytest.mark.parametrize("move", ["start", "complete"])
def test_start_and_complete_when_blocked_are_refused_as_blocked(move: str) -> None:
    error = refused(move, "blocked", "T-0001", GONE)  # type: ignore[arg-type]
    assert (type(error), str(error)) == (BlockedError, "T-0001 is blocked: unblock it first")


@pytest.mark.parametrize("move", ["start", "complete", "remove"])
def test_start_complete_and_remove_when_completed_are_refused_as_completed(move: str) -> None:
    error = refused(move, "completed", "T-0001", GONE)  # type: ignore[arg-type]
    assert (type(error), str(error)) == (CompletedAlreadyError, "T-0001 is completed already")


def test_complete_in_backlog_is_refused_as_not_started() -> None:
    error = refused("complete", "backlog", "T-0001", GONE)
    assert (type(error), str(error)) == (NotStartedError, "T-0001 is in Backlog: start it first")


@pytest.mark.parametrize("move", ["start", "complete", "remove"])
def test_start_complete_and_remove_when_removed_are_refused_as_its_own(move: str) -> None:
    assert refused(move, "removed", "T-0001", GONE) is GONE  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("move", "state"),
    [
        ("start", "backlog"),
        ("block", "started"),
        ("unblock", "blocked"),
        ("complete", "started"),
        ("remove", "backlog"),
        ("remove", "started"),
        ("remove", "blocked"),
    ],
)
def test_a_state_that_takes_the_move_is_no_refusal(move: str, state: StateName) -> None:
    with pytest.raises(LookupError, match=r"takes the move"):
        refused(move, state, "T-0001", GONE)  # type: ignore[arg-type]
