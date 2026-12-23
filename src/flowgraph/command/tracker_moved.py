"""The shell of the moves fgraph tracker pull takes from the tracker: the removals made on main,
the blocks and unblocks made where the Tasks of each work item are written, and the counterparts
put back through the port.

It lives in command/ since it moves the items through remove_any_item, block_any_item
and unblock_any_item, as fgraph remove, block and unblock do.
"""

from collections.abc import Iterable, Mapping
from typing import assert_never

from flowgraph.command.block import block_any_item, unblock_any_item
from flowgraph.command.react import react
from flowgraph.command.remove import remove_any_item
from flowgraph.item.commands import Written
from flowgraph.record import Config, Now
from flowgraph.record.tracker import Tracker
from flowgraph.store.store import Store
from flowgraph.tracker.port import ExternalName, Port, Text, TokenRefusedError, TrackerError
from flowgraph.tracker.pull import PutBack
from flowgraph.tracker.pull_moves import (
    WAITING_ON,
    Moves,
    StepBack,
    block_reason,
    removal_reason,
)
from flowgraph.tracker.push import token_refused

# What a put back did: the texts put back, the steps put back, and the failure that ended it.
PutBackDone = tuple[list[PutBack], list[StepBack], TrackerError | None]


def blocked_in(
    moves: Moves, elsewhere: Mapping[str, Store], store: Store, now: Now, config: Config
) -> None:
    """Block or unblock each started work item the moves name, in the store elsewhere gives
    under its id, the record of its worktree, else in the store of main."""
    tag, zone = config.tracker.tag_blocked, config.time.zone
    for each in moves.blocks:
        held = elsewhere.get(each.id, store)
        if each.blocked:
            block_any_item(each.id, block_reason(each, tag, zone), WAITING_ON, held, now)
        else:
            unblock_any_item(each.id, held)


def removed_on_main(moves: Moves, store: Store, now: Now, config: Config) -> list[Written]:
    """Remove each item the moves name on main, with its reason, a Feature with its work items
    in Backlog; the writes, so the branch of a started one goes once they are committed."""
    return [
        react(
            remove_any_item(each.id, removal_reason(each, config.time.zone), store, now),
            store,
            now,
            config,
        )
        for each in moves.removed
    ]


def _put_back(port: Port, each: PutBack | StepBack) -> None:
    """Put the counterpart back: its text, or its state and its tag."""
    match each:
        case PutBack():
            port.write_text(Text(ExternalName(each.name), each.title, each.description))
        case StepBack():
            port.step(each.step)
        case _ as unreachable:
            assert_never(unreachable)


def _done(done: Iterable[PutBack | StepBack], failure: TrackerError | None) -> PutBackDone:
    """The texts and the steps put back, and the failure naming the counterparts put back
    before it, none when every one was put back."""
    texts: list[PutBack] = []
    steps: list[StepBack] = []
    names: list[str] = []
    for each in done:
        match each:
            case PutBack():
                texts.append(each)
                names.append(each.name)
            case StepBack():
                steps.append(each)
                names.append(str(each.step.name))
            case _ as unreachable:
                assert_never(unreachable)
    if failure is None:
        return texts, steps, None
    kept = ", ".join(names) or "none"
    told = f"{failure} -- the text of the counterparts put back is kept: {kept}"
    return texts, steps, TrackerError(told)


def put_back(
    port: Port, texts: Iterable[PutBack], steps: Iterable[StepBack], tracker: Tracker
) -> PutBackDone:
    """Put each counterpart back to the text of its item, then each to its state and its tag,
    in turn; those put back, and the failure of the tracker that ended it early."""
    done: list[PutBack | StepBack] = []
    for each in (*texts, *steps):
        try:
            _put_back(port, each)
        except TokenRefusedError as refused:
            return _done(done, token_refused(refused, tracker))
        except TrackerError as failure:
            return _done(done, failure)
        done.append(each)
    return _done(done, None)
