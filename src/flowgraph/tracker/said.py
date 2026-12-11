"""The said of a tracker command and of a move that follows it: the writes committed, the
counterparts brought in step, and the warning of a tracker not reached."""

from dataclasses import dataclass, replace
from pathlib import Path

from flowgraph.development.commit import OpenGit, Said, commit_written
from flowgraph.record import Config
from flowgraph.record.config import ConfigError
from flowgraph.record.tracker import Tracker
from flowgraph.store.store import Store
from flowgraph.tracker import push_rows, push_written
from flowgraph.tracker.port import OpenTracker
from flowgraph.tracker.push import PushRow, tracker_access
from flowgraph.tracker.step import steps_of
from flowgraph.tracker.token import read_token

# The commands that move a work item or a Feature, after which its counterpart is stepped.
MOVES = frozenset({"start", "block", "unblock", "complete", "land", "remove"})


def push_said(
    store: Store, config: Config, open_tracker: OpenTracker, record: Path, open_git: OpenGit
) -> Said:
    """Push the counterparts, commit the names they were given and say the lines of the push.

    When the tracker fails midway, the names got before are committed, then its failure is
    raised, so the restore of a refusal does not take them back.
    """
    pushed = push_written(store, config.tracker, open_tracker)
    said = commit_written(pushed.written, store, record, open_git, config)
    if pushed.failure is not None:
        raise pushed.failure
    return said


@dataclass(frozen=True)
class Before:
    """The rows of the push as they stood before a move."""

    rows: list[PushRow]


def before_move(command: str, store: Store, tracker: Tracker) -> Before | None:
    """The rows before the move the command makes; None when it is no move or no tracker is set,
    and then none is read."""
    if command not in MOVES or tracker.name is None:
        return None
    return Before(push_rows(store))


def _not_reached(ids: list[str], reason: object) -> str:
    """The one line that names the items left behind and what brings them in step."""
    return (
        f"[WARN] tracker not reached: {', '.join(ids)} -- fgraph tracker push brings them in "
        f"step: {reason}\n"
    )


def followed(
    before: Before | None, store: Store, tracker: Tracker, open_tracker: OpenTracker, said: Said
) -> Said:
    """The said of a move, once its record is committed, with its counterparts brought in step.

    The items whose bucket or blocked flag the move changed are stepped through the tracker
    open_tracker opens. A failure, of the token, the mapping or the tracker, leaves the move as
    it stands, its status as it is, and adds one [WARN] line naming the items left behind.
    """
    if before is None:
        return said
    after = push_rows(store)
    ids = {str(row.external_name): row.id for row in after if row.external_name}
    held = {row.id: (row.bucket, row.blocked) for row in before.rows}
    left = sorted(
        row.id
        for row in after
        if row.external_name and held.get(row.id) != (row.bucket, row.blocked)
    )
    try:
        steps = steps_of(before.rows, after, tracker)
        if steps:
            port = open_tracker(tracker_access(tracker, read_token))
            for step in steps:
                port.step(step)
                left.remove(ids[step.name])
    except ConfigError as failure:
        return replace(said, warning=said.warning + _not_reached(left, failure))
    return said
