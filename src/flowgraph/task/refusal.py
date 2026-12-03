"""The words of the refusals the moves of a Task, a work item and a Feature share.

refused states the refusal of a move the three aggregates share, by the state it is refused in;
each aggregate keeps its own states and its own case of the state that takes the move (U-0033).
"""

from typing import Literal, assert_never

from flowgraph.task.model import (
    BlockedError,
    CompletedAlreadyError,
    NotBlockedError,
    NotStartedError,
    StateName,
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


# A move the Task, the work item and the Feature refuse alike.
type Move = Literal["block", "unblock"]


def refused(move: Move, state: StateName, named: str, gone: Exception) -> Exception:
    """The refusal of the move of the item named in that state; gone, the item's own, when removed.

    Raises LookupError when the state takes the move: the caller's own case takes it first.
    """
    match move, state:
        case "unblock", "backlog" | "started" | "completed" | "removed":
            return NotBlockedError(f"{named} is not blocked")
        case "block", "removed":
            return gone
        case "block", "completed":
            return completed_already(named)
        case "block", "blocked":
            return BlockedError(f"{named} is blocked already")
        case "block", "backlog":
            return in_backlog(named)
        case ("block", "started") | ("unblock", "blocked"):
            raise LookupError(f"{state} takes the move {move}: it is no refusal")
        case _ as unreachable:
            assert_never(unreachable)
