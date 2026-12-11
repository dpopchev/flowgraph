"""The shell of the moves fgraph tracker pull takes from the tracker: the removals made on main,
and the blocks and unblocks made where the Tasks of each work item are written.

It lives in command/ since it moves the items through remove_named, block_named and
unblock_named, as fgraph remove, block and unblock do.
"""

from collections.abc import Mapping

from flowgraph.command.block import block_named, unblock_named
from flowgraph.command.react import reacted
from flowgraph.command.remove import remove_named
from flowgraph.item.commands import Written
from flowgraph.record import Config, Now
from flowgraph.store.store import Store
from flowgraph.tracker.pull_moves import WAITING_ON, Moves, block_reason, removal_reason


def blocked_in(
    moves: Moves, elsewhere: Mapping[str, Store], store: Store, now: Now, config: Config
) -> None:
    """Block or unblock each started work item the moves name, in the store elsewhere gives
    under its id, the record of its worktree, else in the store of main."""
    tag, zone = config.tracker.tag_blocked, config.time.zone
    for each in moves.blocks:
        held = elsewhere.get(each.id, store)
        if each.blocked:
            block_named(each.id, block_reason(each, tag, zone), WAITING_ON, held, now)
        else:
            unblock_named(each.id, held)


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
