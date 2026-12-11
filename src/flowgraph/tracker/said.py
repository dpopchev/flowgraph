"""The said of a tracker command and of a move that follows it: the writes committed, the
counterparts brought in step, and the warning of a tracker not reached."""

from dataclasses import dataclass, replace
from pathlib import Path

from flowgraph.development.commit import OpenGit, Said, commit_written
from flowgraph.development.on_main import check_on_main
from flowgraph.development.worktrees import written_in
from flowgraph.item.commands import Written
from flowgraph.item.id import parse_work_item_id_of_any_kind
from flowgraph.record import Config
from flowgraph.record.config import ConfigError
from flowgraph.record.listing import Bucket
from flowgraph.record.tracker import Tracker
from flowgraph.store.store import OpenStore, Store, open_files
from flowgraph.tracker import MESSAGE, push_rows, push_written
from flowgraph.tracker.last import LAST, merged, read_last, write_last
from flowgraph.tracker.port import OpenTracker
from flowgraph.tracker.push import PushRow, tracker_access
from flowgraph.tracker.step import steps_of
from flowgraph.tracker.token import read_token

# The commands that move a work item or a Feature, after which its counterpart is stepped.
MOVES = frozenset({"start", "block", "unblock", "complete", "land", "remove"})


def _written_in(store: Store, record: Path, open_git: OpenGit) -> dict[str, Path]:
    """The record of its worktree under the id of each unnamed started work item whose Tasks
    are written there."""
    places: dict[str, Path] = {}
    for row in push_rows(store):
        started = row.kind != "feature" and row.bucket == Bucket.IN_PROGRESS.value
        if not started or row.external_name is not None:
            continue
        where = written_in(record, open_git, parse_work_item_id_of_any_kind(row.id))
        if where is not None:
            places[row.id] = where
    return places


def push_said(
    store: Store,
    config: Config,
    open_tracker: OpenTracker,
    record: Path,
    open_git: OpenGit,
    open_store: OpenStore = open_files,
) -> Said:
    """Push the counterparts, commit the names they were given and say the lines of the push.

    The name of a started work item whose Tasks are written in its worktree is written in the
    file that worktree holds, opened by open_store, and committed there, one commit of its
    branch, before the names of main are; the landing brings it to main. When the tracker fails
    midway, the names got before are committed, then its failure is raised, so the restore of a
    refusal does not take them back. Off main it raises NotOnMainError naming main, as fgraph
    release does, before the tracker is opened, so nothing is created and nothing committed.
    """
    check_on_main("fgraph tracker push", "runs", record, open_git)
    kept = read_last(record)
    places = _written_in(store, record, open_git)
    elsewhere = {each: open_store(where) for each, where in places.items()}
    pushed = push_written(store, config.tracker, open_tracker, elsewhere)
    for each, where in places.items():
        commit_written(Written("", MESSAGE), elsewhere[each], where, open_git, config)
    write_last(record, merged(kept, pushed.last))
    also = replace(pushed.written, also=(LAST,))
    said = commit_written(also, store, record, open_git, config)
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
