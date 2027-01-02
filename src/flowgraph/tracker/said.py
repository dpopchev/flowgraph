"""The said of a tracker command and of a move that follows it: the writes committed, the
counterparts brought in step, and the warning of a tracker not reached."""

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

from flowgraph.development.commit import OpenGit, Said, commit_written, kept_in
from flowgraph.development.git import GitError
from flowgraph.development.git_command import NO_IDENTITY
from flowgraph.development.on_main import check_on_main
from flowgraph.development.worktrees import written_in
from flowgraph.item.commands import Written
from flowgraph.item.id import parse_work_item_id_of_any_kind
from flowgraph.record import Config
from flowgraph.record.config import ConfigError
from flowgraph.record.listing import Bucket
from flowgraph.record.tracker import Tracker
from flowgraph.store.store import HELD_KINDS, OpenStore, Store, open_files
from flowgraph.task import Move
from flowgraph.tracker import MESSAGE, Left, push_rows, push_written
from flowgraph.tracker.description import described
from flowgraph.tracker.drift import IN_STEP, Drift, DriftRow, drift_text, drifts_of
from flowgraph.tracker.last import (
    LAST,
    Last,
    merged,
    read_last,
    read_last_text,
    restore_last,
    write_last,
)
from flowgraph.tracker.new_lines import listed_text, removed_names
from flowgraph.tracker.port import OpenTracker, TokenRefusedError, TrackerError
from flowgraph.tracker.push import PushRow, access_of, token_refused
from flowgraph.tracker.step import steps_of
from flowgraph.tracker.stepping import gone_lines
from flowgraph.tracker.team import area_under
from flowgraph.tracker.token import read_token
from flowgraph.tracker.wrong_name import told_apart
from flowgraph.work_kind import WorkKind

# The exit status of a push a failure ended after it named counterparts left or gone.
FAILED = 2

# The commands that move a work item or a Feature, after which its counterpart is stepped: its
# moves and the land, which no state refuses of its own, so it is no member of Move.
LAND = "land"
MOVES = frozenset({*Move, LAND})


def _written_in(store: Store, record: Path, open_git: OpenGit) -> dict[str, Path]:
    """The record of its worktree under the id of each unnamed started work item whose Tasks
    are written there."""
    places: dict[str, Path] = {}
    for row in push_rows(store):
        started = row.kind != WorkKind.FEATURE and row.bucket == Bucket.IN_PROGRESS.value
        if not started or row.external_name is not None:
            continue
        where = written_in(record, open_git, parse_work_item_id_of_any_kind(row.id, HELD_KINDS))
        if where is not None:
            places[row.id] = where
    return places


def _refuse_no_identity(store: Store, config: Config, record: Path, open_git: OpenGit) -> None:
    """Raise the GitError of a commit git would refuse for no identity, before any create.

    Only where a counterpart is to be created and the names would be committed: commits on and
    a work tree that keeps the record. Its line is the one a refused commit gives.
    """
    work_tree = kept_in(record, open_git)
    if work_tree is None or not config.git.commit:
        return
    if all(row.external_name for row in push_rows(store)):
        return
    if not work_tree.identity_known():
        raise GitError(NO_IDENTITY)


def left_lines(left: Sequence[Left]) -> str:
    """The [WARN] line of each counterpart left as it is, in the order given."""
    return "".join(
        f"[WARN] {each.id} {each.name} left as it is: it is {each.held} in the tracker, "
        f"the record implies {each.implied} -- fgraph tracker pull resolves it\n"
        for each in left
    )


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
    Where a counterpart is to be created and git has no identity, it raises GitError with the
    line of a refused commit before any create, so nothing is created either. A counterpart the
    tracker does not hold is named by a [WARN] line and the push exits 0 when every other step
    was taken; a failure ends it as raised, or, when a counterpart was left or gone before it,
    said with their lines and the status 2.
    """
    check_on_main("fgraph tracker push", "runs", record, open_git)
    _refuse_no_identity(store, config, record, open_git)
    kept = read_last(record)
    places = _written_in(store, record, open_git)
    elsewhere = {each: open_store(where) for each, where in places.items()}
    pushed = push_written(store, config.tracker, open_tracker, elsewhere, kept)
    for each, where in places.items():
        commit_written(Written("", MESSAGE), elsewhere[each], where, open_git, config)
    last_text = read_last_text(record)
    write_last(record, merged(kept, pushed.last))
    also = replace(pushed.written, also=(LAST,))
    try:
        said = commit_written(also, store, record, open_git, config)
    except GitError:
        restore_last(record, last_text)
        raise
    lines = left_lines(pushed.left) + gone_lines(pushed.gone)
    if pushed.failure is not None and lines:
        return Said("", f"{said.warning}{lines}fgraph: error: {pushed.failure}\n", FAILED)
    if pushed.failure is not None:
        raise pushed.failure
    return replace(said, warning=said.warning + lines)


def drift_rows(store: Store) -> list[DriftRow]:
    """Every Feature and work item that names its counterpart, as a row of the drift."""
    return [
        DriftRow(
            row.id,
            row.external_name,
            row.title,
            described(store, row.id, row.kind),
            row.bucket,
            row.blocked,
        )
        for row in push_rows(store)
        if row.external_name
    ]


def drift_said(
    store: Store, config: Config, open_tracker: OpenTracker, record: Path, open_git: OpenGit
) -> Said:
    """Say what was changed in the tracker since the record last wrote it, one line per drift.

    Reads the counterparts under tracker.area, else the area of tracker.team (read once),
    through the tracker open_tracker opens and
    compares them with the items that name them and with what the push last kept; an item in
    Backlog or started whose counterpart is not among them is printed as gone. It writes
    nothing and takes no lock. Off main it raises NotOnMainError, as the push does. Raises
    ConfigError naming tracker.area (and the team) when neither gives one, or another key
    unset, TokenMissingError for a token file missing,
    TokenRefusedError when the tracker refuses the token, or TrackerError when it refuses or fails.
    """
    check_on_main("fgraph tracker drift", "runs", record, open_git)
    kept = read_last(record)
    port = open_tracker(access_of(config.tracker, read_token))
    try:
        seen = port.read_all(area_under(config.tracker, port.read_team))
    except TokenRefusedError as refused:
        raise token_refused(refused, config.tracker) from refused
    found = drifts_of(drift_rows(store), kept, seen, config.tracker)
    drifts = [each for each in found if isinstance(each, Drift)]
    listed = listed_text(found, config.tracker, removed_names(seen, config.tracker))
    text = (drift_text(drifts, config.time.zone) if drifts else "") + listed
    return Said(text or IN_STEP)


@dataclass(frozen=True)
class Before:
    """The rows of the push as they stood before a move, and what the push last wrote."""

    rows: list[PushRow]
    last: Last = field(default_factory=dict)


def _states_of(tracker: Tracker, bucket: str | None) -> tuple[str, ...]:
    """The state written for the bucket, then the states its list holds: those a counterpart of
    an item in the bucket may hold."""
    written = tracker.states.get(str(bucket))
    return (*(() if written is None else (written,)), *tracker.states_also.get(str(bucket), ()))


def before_move(command: str, store: Store, tracker: Tracker, record: Path) -> Before | None:
    """The rows before the move the command makes and the last-written values of the record;
    None when it is no move or no tracker is set, and then none is read."""
    if command not in MOVES or tracker.name is None:
        return None
    return Before(push_rows(store), read_last(record))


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
    open_tracker opens, except one whose external name the rule refuses: it is named by a [WARN]
    line and not stepped. A failure, of the token, the mapping or the tracker, leaves the move as
    it stands, its status as it is, and adds one [WARN] line naming the items left behind.
    A counterpart whose state is neither the one its item implies, the last-written one nor the
    one its item implied before the move, nor one the list of either bucket holds, is left as it
    is, named by a [WARN] line of its own.
    """
    if before is None:
        return said
    after = push_rows(store)
    ids = {str(row.external_name): row.id for row in after if row.external_name}
    left, warned = told_apart(before.rows, after, tracker.name)
    earlier = {row.id: _states_of(tracker, row.bucket) for row in before.rows}
    kept: list[Left] = []
    try:
        steps = steps_of(before.rows, after, tracker, before.last)
        steps = [each for each in steps if ids[each.name] in left]
        if steps:
            port = open_tracker(access_of(tracker, read_token))
            for step in steps:
                accepted = (*step.accepted, *earlier.get(ids[step.name], ()))
                held = port.step(replace(step, accepted=tuple(dict.fromkeys(accepted))))
                left.remove(ids[step.name])
                if held is not None:
                    kept.append(Left(ids[step.name], step.name, held, step.state))
    except (ConfigError, TrackerError) as failure:
        warning = said.warning + warned + left_lines(kept) + _not_reached(left, failure)
        return replace(said, warning=warning)
    return replace(said, warning=said.warning + warned + left_lines(kept))
