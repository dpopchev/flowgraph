"""The lines of the actions of a domain, in the listing of a term, as text and as JSON (S-0389).

Pure. The first FIRST actions of each kind are listed and the rest are one line with their count;
under a move the first RUN commands that run it, one line each, and the count of the rest (S-0393).
"""

from flowgraph.about.domains_moves import Action, Actions

RUN = 3


def _action_line(action: Action, move: bool) -> str:
    """A function with the types it takes, and with the types it returns for a move, then under a
    move the commands that run it."""
    taken = ", ".join(action.takes)
    seen = f"{taken} -> {', '.join(action.gives)}" if move else taken
    shown = action.run_by[:RUN]
    more = len(action.run_by) - RUN
    return (
        f"        {action.name}  {seen}\n"
        + "".join(f"          run by  {each.name}  {each.domain}\n" for each in shown)
        + (f"          {more} more commands\n" if more > 0 else "")
    )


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
    moves = _kind_text("states", "states", actions.moves, True, first)
    updates = _kind_text("updates", "updates", actions.updates, False, first)
    return (moves or "      no other state\n") + updates


def _action_json(each: Action, move: bool) -> dict[str, object]:
    """An action as JSON, a move with the name and the domain of each command that runs it."""
    made: dict[str, object] = {
        "path": each.path,
        "name": each.name,
        "takes": list(each.takes),
        "gives": list(each.gives),
    }
    if move:
        made["run_by"] = [{"name": one.name, "domain": one.domain} for one in each.run_by]
    return made


def _kind_json(found: tuple[Action, ...], first: int, move: bool) -> dict[str, object]:
    """The first actions of a kind and the count of the rest."""
    return {
        "actions": [_action_json(each, move) for each in found[:first]],
        "folded": max(len(found) - first, 0),
    }


def actions_json(actions: Actions | None, first: int) -> dict[str, object] | None:
    """The moves and the updates of a domain; null for a domain with no class of the term."""
    if actions is None:
        return None
    return {
        "moves": _kind_json(actions.moves, first, True),
        "updates": _kind_json(actions.updates, first, False),
    }
