"""The lines of the actions of a domain, in the listing of a term, as text and as JSON (S-0389).

Pure. The first FIRST actions of each kind are listed and the rest are one line with their count.
"""

from flowgraph.about.domains_moves import Action, Actions


def _action_line(action: Action, move: bool) -> str:
    """A function with the types it takes, and with the types it returns for a move."""
    taken = ", ".join(action.takes)
    seen = f"{taken} -> {', '.join(action.gives)}" if move else taken
    return f"        {action.name}  {seen}\n"


def _kind_text(kind: str, rest: str, found: tuple[Action, ...], move: bool, first: int) -> str:
    """The heading of a kind, its first actions and the count of the rest; empty for none."""
    if not found:
        return ""
    folded = len(found) - first
    return (
        f"      {kind}\n"
        + "".join(_action_line(each, move) for each in found[:first])
        + (f"        {folded} more {rest}\n" if folded > 0 else "")
    )


def actions_text(actions: Actions, first: int) -> str:
    """The lines under the block of a domain: the moves, or that there is none, then the updates."""
    moves = _kind_text("changes state", "changes of state", actions.moves, True, first)
    updates = _kind_text("updates", "updates", actions.updates, False, first)
    return (moves or "      no change of state\n") + updates


def _kind_json(found: tuple[Action, ...], first: int) -> dict[str, object]:
    """The first actions of a kind and the count of the rest."""
    return {
        "actions": [
            {
                "path": each.path,
                "name": each.name,
                "takes": list(each.takes),
                "gives": list(each.gives),
            }
            for each in found[:first]
        ],
        "folded": max(len(found) - first, 0),
    }


def actions_json(actions: Actions | None, first: int) -> dict[str, object] | None:
    """The moves and the updates of a domain; null for a domain with no class of the term."""
    if actions is None:
        return None
    return {
        "moves": _kind_json(actions.moves, first),
        "updates": _kind_json(actions.updates, first),
    }
