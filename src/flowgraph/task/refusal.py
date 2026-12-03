"""The words of the refusals the moves of a Task, a work item and a Feature share."""

from flowgraph.task.model import BlockedError, CompletedAlreadyError, NotStartedError


def completed_already(named: str, refused: str = "") -> CompletedAlreadyError:
    """The refusal of a move of an item that is completed already."""
    return CompletedAlreadyError(f"{refused}{named} is completed already")


def in_backlog(named: str) -> NotStartedError:
    """The refusal of a move of an item still in Backlog."""
    return NotStartedError(f"{named} is in Backlog: start it first")


def unblock_first(named: str) -> BlockedError:
    """The refusal of a move of an item that is blocked."""
    return BlockedError(f"{named} is blocked: unblock it first")
