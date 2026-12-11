"""The shell of the moves fgraph tracker pull takes from the tracker: the removals made on main.

It lives in command/ since it moves the items through remove_named, as fgraph remove does.
"""

from flowgraph.command.react import reacted
from flowgraph.command.remove import remove_named
from flowgraph.item.commands import Written
from flowgraph.record import Config, Now
from flowgraph.store.store import Store
from flowgraph.tracker.pull_moves import Moves, removal_reason


def removed_on_main(moves: Moves, store: Store, now: Now, config: Config) -> list[Written]:
    """Remove each item the moves name on main, with its reason, a Feature with its work items
    in Backlog; the writes, so the branch of a started one goes once they are committed."""
    return [
        reacted(
            remove_named(each.id, removal_reason(each, config.time.zone), store, now),
            store,
            now,
            config,
        )
        for each in moves.removed
    ]
