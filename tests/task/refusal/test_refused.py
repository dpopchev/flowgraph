"""The refusal of a start, block, unblock, complete and remove, by the state it is refused in."""

import pytest

from flowgraph.task import (
    BlockedError,
    CompletedAlreadyError,
    Move,
    NotBlockedError,
    NotStartedError,
    StartedAlreadyError,
    StateName,
    refused,
)

pytestmark = pytest.mark.model

GONE = ValueError("T-0001 is removed already")


def test_block_in_backlog_is_refused_as_not_started() -> None:
    error = refused(Move.BLOCK, StateName.BACKLOG, "T-0001", GONE)
    assert (type(error), str(error)) == (NotStartedError, "T-0001 is in Backlog: start it first")


def test_block_when_blocked_is_refused_as_blocked() -> None:
    error = refused(Move.BLOCK, StateName.BLOCKED, "T-0001", GONE)
    assert (type(error), str(error)) == (BlockedError, "T-0001 is blocked already")


def test_block_when_completed_is_refused_as_completed() -> None:
    error = refused(Move.BLOCK, StateName.COMPLETED, "T-0001", GONE)
    assert (type(error), str(error)) == (CompletedAlreadyError, "T-0001 is completed already")


def test_block_when_removed_is_refused_as_its_own() -> None:
    assert refused(Move.BLOCK, StateName.REMOVED, "T-0001", GONE) is GONE


@pytest.mark.parametrize(
    "state",
    [StateName.BACKLOG, StateName.STARTED, StateName.COMPLETED, StateName.REMOVED],
)
def test_unblock_is_refused_as_not_blocked(state: StateName) -> None:
    error = refused(Move.UNBLOCK, state, "T-0001", GONE)
    assert (type(error), str(error)) == (NotBlockedError, "T-0001 is not blocked")


def test_start_when_started_is_refused_as_started_already() -> None:
    error = refused(Move.START, StateName.STARTED, "T-0001", GONE)
    assert (type(error), str(error)) == (StartedAlreadyError, "T-0001 is started already")


@pytest.mark.parametrize("move", [Move.START, Move.COMPLETE])
def test_start_and_complete_when_blocked_are_refused_as_blocked(move: Move) -> None:
    error = refused(move, StateName.BLOCKED, "T-0001", GONE)
    assert (type(error), str(error)) == (BlockedError, "T-0001 is blocked: unblock it first")


@pytest.mark.parametrize("move", [Move.START, Move.COMPLETE, Move.REMOVE])
def test_start_complete_and_remove_when_completed_are_refused_as_completed(move: Move) -> None:
    error = refused(move, StateName.COMPLETED, "T-0001", GONE)
    assert (type(error), str(error)) == (CompletedAlreadyError, "T-0001 is completed already")


def test_complete_in_backlog_is_refused_as_not_started() -> None:
    error = refused(Move.COMPLETE, StateName.BACKLOG, "T-0001", GONE)
    assert (type(error), str(error)) == (NotStartedError, "T-0001 is in Backlog: start it first")


@pytest.mark.parametrize("move", [Move.START, Move.COMPLETE, Move.REMOVE])
def test_start_complete_and_remove_when_removed_are_refused_as_its_own(move: Move) -> None:
    assert refused(move, StateName.REMOVED, "T-0001", GONE) is GONE


@pytest.mark.parametrize(
    ("move", "state"),
    [
        (Move.START, StateName.BACKLOG),
        (Move.BLOCK, StateName.STARTED),
        (Move.UNBLOCK, StateName.BLOCKED),
        (Move.COMPLETE, StateName.STARTED),
        (Move.REMOVE, StateName.BACKLOG),
        (Move.REMOVE, StateName.STARTED),
        (Move.REMOVE, StateName.BLOCKED),
    ],
)
def test_a_state_that_takes_the_move_is_no_refusal(move: Move, state: StateName) -> None:
    with pytest.raises(LookupError, match=r"takes the move"):
        refused(move, state, "T-0001", GONE)
