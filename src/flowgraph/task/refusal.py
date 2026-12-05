"""The words of the refusals the moves of a Task, a work item and a Feature share.

refused states the refusal of a move the three aggregates share, by the state it is refused in;
each aggregate keeps its own states and its own case of the state that takes the move (U-0033).
"""

from enum import StrEnum
from typing import assert_never

from flowgraph.task.model import (
    BlockedError,
    CompletedAlreadyError,
    NotBlockedError,
    NotStartedError,
    StartedAlreadyError,
    StateName,
    TaskRemovedError,
)


def completed_already(named: str, refused: str = "") -> CompletedAlreadyError:
    """The refusal of a move of an item already completed."""
    return CompletedAlreadyError(f"{refused}{named} is completed already")


def in_backlog(named: str) -> NotStartedError:
    """The refusal of a move of an item still in Backlog."""
    return NotStartedError(f"{named} is in Backlog: start it first")


def unblock_first(named: str) -> BlockedError:
    """The refusal of a move of an item that is blocked."""
    return BlockedError(f"{named} is blocked: unblock it first")


def not_blocked(named: str, refused: str = "") -> NotBlockedError:
    """The refusal of an unblock of an item that is not blocked."""
    return NotBlockedError(f"{refused}{named} is not blocked")


def started_already(named: str, refused: str = "") -> StartedAlreadyError:
    """The refusal of a start of an item already started."""
    return StartedAlreadyError(f"{refused}{named} is started already")


def is_blocked(named: str, refused: str = "", rest: str = "") -> BlockedError:
    """The refusal of a move of an item that is blocked already, with an optional rest."""
    return BlockedError(f"{refused}{named} is blocked{rest}")


def task_removed(named: str) -> TaskRemovedError:
    """The refusal of a move of a Task already removed."""
    return TaskRemovedError(f"{named} is removed already")


class Move(StrEnum):
    """A move the Task, the work item and the Feature refuse alike."""

    START = "start"
    BLOCK = "block"
    UNBLOCK = "unblock"
    COMPLETE = "complete"
    REMOVE = "remove"


def refused(move: Move, state: StateName, named: str, gone: Exception) -> Exception:
    """The refusal of the move of the item named in that state; gone, the item's own, when removed.

    Raises LookupError when the state takes the move: the caller's own case takes it first.
    """
    match move, state:
        case (
            Move.UNBLOCK,
            StateName.BACKLOG | StateName.STARTED | StateName.COMPLETED | StateName.REMOVED,
        ):
            return not_blocked(named)
        case _, StateName.REMOVED:
            return gone
        case Move.START | Move.BLOCK | Move.COMPLETE | Move.REMOVE, StateName.COMPLETED:
            return completed_already(named)
        case Move.START, StateName.STARTED:
            return started_already(named)
        case Move.START | Move.COMPLETE, StateName.BLOCKED:
            return unblock_first(named)
        case Move.BLOCK, StateName.BLOCKED:
            return BlockedError(f"{named} is blocked already")
        case Move.BLOCK | Move.COMPLETE, StateName.BACKLOG:
            return in_backlog(named)
        case (
            (Move.START, StateName.BACKLOG)
            | (Move.BLOCK, StateName.STARTED)
            | (Move.UNBLOCK, StateName.BLOCKED)
            | (Move.COMPLETE, StateName.STARTED)
            | (Move.REMOVE, StateName.BACKLOG | StateName.STARTED | StateName.BLOCKED)
        ):
            raise LookupError(f"{state} takes the move {move}: it is no refusal")
        case _ as unreachable:
            assert_never(unreachable)
