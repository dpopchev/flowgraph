"""fgraph tracker pull, and the one entry of the tracker actions that reach the tracker.

The shell of `flowgraph.tracker.pull`: it reads the counterparts, then amends each item that
takes its text, puts back each counterpart through the port, and commits the files with what
was last written. It lives in command/ since it amends through amend_named, and tracker/
importing command/ would make the two subpackages import each other.
"""

import argparse
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from datetime import tzinfo
from pathlib import Path

from flowgraph.across.feature_item import is_feature_id
from flowgraph.command.amend import amend_named
from flowgraph.command.tracker_moved import blocked_in, removed_on_main
from flowgraph.development.commit import OpenGit, Said, commit_written
from flowgraph.development.git import GitError
from flowgraph.development.on_main import check_on_main
from flowgraph.development.remove_started import branch_removed
from flowgraph.development.worktrees import written_in
from flowgraph.item.commands import Written
from flowgraph.item.id import parse_work_item_id_of_any_kind
from flowgraph.knowledge import DEVIATION, make_knowledge_line
from flowgraph.record import Config, Now
from flowgraph.record.config_file import Resolution
from flowgraph.record.listing import Bucket
from flowgraph.record.tracker import Tracker
from flowgraph.store.store import OpenStore, Store, open_files
from flowgraph.tracker import push_rows
from flowgraph.tracker.drift import Drift, DriftRow, New, drifts_of, shown_at
from flowgraph.tracker.last import (
    LAST,
    Last,
    merged,
    read_last,
    read_last_text,
    restore_last,
    write_last,
)
from flowgraph.tracker.port import (
    ExternalName,
    OpenTracker,
    Port,
    Seen,
    Text,
    TokenRefusedError,
    TrackerError,
)
from flowgraph.tracker.pull import Pulled, PutBack, Taken, pull_text, pulled
from flowgraph.tracker.pull_moves import moves_last, moves_lines, moves_of, with_moves
from flowgraph.tracker.push import place_of, token_refused, tracker_access
from flowgraph.tracker.said import drift_rows, drift_said, push_said
from flowgraph.tracker.token import read_token
from flowgraph.work_item import Amendment

# The message of the commits of a pull, typed fgraph when every file is under the record.
PULLED = "chore: take the text of the counterparts edited in the tracker"


@dataclass(frozen=True)
class Answer:
    """What a pull is asked to answer: the ids of the items whose drifts it answers, every item
    for none, and the resolution in place of tracker.resolution-text, none to keep the key."""

    ids: frozenset[str] = frozenset()
    resolution: Resolution | None = None


def deviation_text(each: Taken, zone: tzinfo) -> str:
    """The deviation of a started item that takes its text: the fields, the counterpart, who
    changed them there and when, in the zone."""
    fields = " and the ".join(each.fields)
    verb, them = ("are", "them") if len(each.fields) > 1 else ("is", "it")
    return (
        f"The {fields} of {each.id} {verb} taken from {each.name} by fgraph tracker pull, as "
        f"{each.by} changed {them} in the tracker at {shown_at(each.at, zone)}."
    )


def _amendment(each: Taken) -> Amendment:
    """The parts of the item the fields taken rewrite."""
    return Amendment(
        title=each.title if "title" in each.fields else None,
        description=each.description if "description" in each.fields else None,
    )


def _places(ids: Iterable[str], record: Path, open_git: OpenGit) -> dict[str, Path]:
    """The record of its worktree under each id of a work item whose Tasks are written there; a
    Feature and a work item with no worktree are written on main."""
    places: dict[str, Path] = {}
    for each in ids:
        if is_feature_id(each):
            continue
        where = written_in(record, open_git, parse_work_item_id_of_any_kind(each))
        if where is not None:
            places[each] = where
    return places


def _take(each: Taken, started: bool, held: Store, now: Now, zone: tzinfo) -> None:
    """Amend the item with the text it takes; a started one with its deviation."""
    deviation = (
        make_knowledge_line(DEVIATION, deviation_text(each, zone), now()) if started else None
    )
    amend_named(each.id, _amendment(each), None, held, deviation)


def _put_back(
    port: Port, put_back: Iterable[PutBack], tracker: Tracker
) -> tuple[list[PutBack], TrackerError | None]:
    """Put each counterpart back to the text of its item, in turn; those put back, and the
    failure of the tracker that ended it early, none when every one was put back."""
    done: list[PutBack] = []
    for each in put_back:
        try:
            port.write_text(Text(ExternalName(each.name), each.title, each.description))
        except TokenRefusedError as refused:
            return done, token_refused(refused, tracker)
        except TrackerError as failure:
            return done, failure
        done.append(each)
    return done, None


def _failed(failure: TrackerError, done: Iterable[PutBack]) -> TrackerError:
    """The failure of a put back, naming the counterparts put back before it."""
    kept = ", ".join(each.name for each in done) or "none"
    return TrackerError(f"{failure} -- the text of the counterparts put back is kept: {kept}")


def answered(
    found: Iterable[Drift | New],
    rows: Iterable[DriftRow],
    seen: Iterable[Seen],
    resolution: Resolution,
    ids: Collection[str],
) -> Pulled:
    """The pull of the drifts found by the resolution; given ids, of their drifts alone, the
    drift of every other item asked, the drifts asked in the order of their ids."""
    if not ids:
        return pulled(found, rows, seen, resolution)
    rows, seen = list(rows), list(seen)
    drifts = [each for each in found if isinstance(each, Drift)]
    given = pulled([each for each in drifts if each.id in ids], rows, seen, resolution)
    rest = pulled([each for each in drifts if each.id not in ids], rows, seen, Resolution.ASK)
    asked = sorted((*given.asked, *rest.asked), key=lambda each: each.id)
    return Pulled(given.taken, given.put_back, tuple(asked))


def pull_said(
    store: Store,
    config: Config,
    open_tracker: OpenTracker,
    record: Path,
    open_git: OpenGit,
    now: Now,
    answer: Answer = Answer(),
    open_store: OpenStore = open_files,
) -> Said:
    """Resolve each title and description edited in the tracker by tracker.resolution-text, or
    by the resolution of the answer, of the items it names alone when it names any.

    The counterparts are read before any write. Under tracker each item in Backlog or started
    takes the text, a started one with its deviation, a started work item whose Tasks are written
    in its worktree there, one commit of its branch; under record each counterpart is put back;
    under ask nothing is written. Under tracker and record the title and the description are kept
    as last written, in one commit with the item files, kept also when a put back fails midway,
    whose failure is then raised; a commit git refuses puts the file back as it was.
    Off main it raises NotOnMainError; an unset key, a refused token and a TrackerError
    of the read are raised before any write.
    """
    check_on_main("fgraph tracker pull", "runs", record, open_git)
    kept = read_last(record)
    port = open_tracker(tracker_access(config.tracker, read_token))
    try:
        seen = port.read_all(place_of(config.tracker).area)
    except TokenRefusedError as refused:
        raise token_refused(refused, config.tracker) from refused
    rows = drift_rows(store)
    found = drifts_of(rows, kept, seen, config.tracker)
    resolution = answer.resolution or config.tracker.resolution_text
    moves = moves_of(found, push_rows(store), config.tracker, answer.ids)
    gone = {each.id for each in moves.removed}
    texts = [each for each in found if isinstance(each, New) or each.id not in gone]
    pull = with_moves(answered(texts, rows, seen, resolution, answer.ids), moves)
    zone = config.time.zone
    if not (pull.taken or pull.put_back or moves.removed or moves.blocks):
        return Said(pull_text(pull, zone))
    ids = {*(each.id for each in pull.taken), *(each.id for each in moves.blocks)}
    places = _places(ids, record, open_git)
    elsewhere = {each: open_store(where) for each, where in places.items()}
    started = {row.id for row in rows if row.bucket == Bucket.IN_PROGRESS.value}
    for each in pull.taken:
        _take(each, each.id in started, elsewhere.get(each.id, store), now, zone)
    blocked_in(moves, elsewhere, store, now, config)
    for each, where in places.items():
        commit_written(Written("", PULLED), elsewhere[each], where, open_git, config)
    removals = removed_on_main(moves, store, now, config)
    done, failure = _put_back(port, pull.put_back, config.tracker)
    written: Last = {
        each.name: {"title": each.title, "description": each.description}
        for each in (*pull.taken, *done)
    }
    last_text = read_last_text(record)
    write_last(record, merged(kept, merged(written, moves_last(moves))))
    text = pull_text(pull, zone, moves_lines(moves))
    try:
        said = commit_written(Written(text, PULLED, also=(LAST,)), store, record, open_git, config)
    except GitError:
        restore_last(record, last_text)
        raise
    for each in removals:
        said = branch_removed(each, said, record, open_git, config)
    if failure is not None:
        raise _failed(failure, done)
    return said


def tracker_said(
    args: argparse.Namespace,
    store: Store,
    config: Config,
    open_tracker: OpenTracker,
    record: Path,
    open_git: OpenGit,
    now: Now,
) -> Said:
    """Run the action of fgraph tracker that reaches the tracker: push, drift or pull."""
    if args.action == "push":
        return push_said(store, config, open_tracker, record, open_git)
    if args.action == "drift":
        return drift_said(store, config, open_tracker, record, open_git)
    given = None if args.resolution is None else Resolution(args.resolution)
    answer = Answer(frozenset(args.ids), given)
    return pull_said(store, config, open_tracker, record, open_git, now, answer)
