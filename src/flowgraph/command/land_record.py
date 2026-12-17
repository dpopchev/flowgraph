"""The record of a landing on a main that takes pull requests alone, carried to the remote main
by one record-pull-request in place of every push of main (F-0057#2).

Under `[delivery] main = "pull-request"` a landing is checked before anything is merged: its
merge is a pull request, since a merge made on main puts there a commit outside the record that no
record-pull-request carries; a tracker is set, to open the record-pull-request in; and under
`[delivery] push` each commit main holds beyond its remote is one of the record.

Such a landing pushes main neither at the merge nor at its end: once whole, under `[delivery]
push`, it carries the commits of the record main holds beyond its remote (the completion, the
start of the next work item, the progress line of the install) by `carry` of
`flowgraph.command.record_pull_request`. With `push` off nothing is carried, and the record waits
for fgraph record push. A carry that fails after the completion keeps the lines of the landing,
says the work item is landed and names fgraph record push, with the status 2.
The tag of the landing waits for the carry (`flowgraph.command.land_checks`): the remote main
holds the head of main once the record is carried, and a carry left open or refused tags nothing.
"""

from pathlib import Path

from flowgraph.command.record_pull_request import (
    COMMAND,
    LeftOpen,
    OutsideRecordError,
    carried_lines,
    carry,
    judged,
)
from flowgraph.development.branch import MAIN
from flowgraph.development.commit import Said, WorkTree
from flowgraph.development.git_command import GitError
from flowgraph.development.way import LandError
from flowgraph.record import Config, ConfigError, Merge, Now
from flowgraph.record.config_key import DELIVERY_MAIN, DEVELOPMENT_MERGE, TRACKER_NAME
from flowgraph.record.layers import MainTakes
from flowgraph.status.watch import Wait
from flowgraph.tracker.port import OpenTracker, TrackerError
from flowgraph.tracker.token import TokenMissingError

# The status of a landing whose carry failed after its completion, as a failed install ends.
NOT_CARRIED = 2


def takes_pull_requests(config: Config) -> bool:
    """Whether the remote main takes pull requests alone, so that a landing pushes main never."""
    return config.delivery.main is MainTakes.PULL_REQUEST


def carrier(item: str, config: Config, open_tracker: OpenTracker | None) -> OpenTracker | None:
    """The tracker a landing on a main that takes pull requests alone carries its record in,
    checked before anything is merged: its merge is a pull request, and a tracker is set.

    None, with nothing checked, where main takes a push. Raises LandError naming the key and the
    command that sets it.
    """
    if not takes_pull_requests(config):
        return None
    merge = config.development.merge
    if merge is not Merge.PULL_REQUEST:
        raise LandError(
            f'{item} cannot land: {DELIVERY_MAIN} = "pull-request" brings the record alone to'
            f' {MAIN} by a pull request, and {DEVELOPMENT_MERGE} = "{merge.value}" merges on'
            f" {MAIN} -- run fgraph config set {DEVELOPMENT_MERGE} pull-request"
        )
    if config.tracker.name is None or open_tracker is None:
        raise LandError(
            f'{item} cannot land: {DELIVERY_MAIN} = "pull-request" carries the record by a'
            f" record-pull-request in the tracker, and no tracker is set -- set {TRACKER_NAME}"
            " with fgraph config set"
        )
    return open_tracker


def check_judged(item: str, work_tree: WorkTree, record: Path) -> None:
    """Check each commit main holds beyond its remote is one a record-pull-request carries,
    before anything is merged.

    Raises LandError with the lines of judged, nothing merged; GitError when git refuses the
    fetch.
    """
    inside = record.resolve().relative_to(work_tree.path.resolve()).as_posix()
    try:
        judged(work_tree.landing.ahead(MAIN), inside)
    except OutsideRecordError as error:
        raise LandError(f"{item} cannot land, nothing is merged: {error}") from error


def carried_at_end(
    item: str,
    sha: str,
    work_tree: WorkTree,
    record: Path,
    config: Config,
    open_tracker: OpenTracker,
    now: Now,
    wait: Wait,
) -> tuple[Said, bool]:
    """Carry the record of the landing of that item at that sha to the remote main by its
    record-pull-request; the line that says it, and whether the remote main then holds main.

    Under the approver developer `carry` opens the record-pull-request, or takes up the open one,
    and leaves it open with the lines that ask for its merge; nothing is approved, completed or
    waited for. A carry refused, by git, the tracker, a key, a token or a commit outside the
    record, is said on the error output with the status 2, the work item landed and fgraph record
    push named; nothing is raised, so the lines of the landing are kept. A record-pull-request
    left open and a carry refused leave the remote main lacking commits of main.
    """
    try:
        done = carry(work_tree, record, config, open_tracker, now, wait)
    except (GitError, TrackerError, OutsideRecordError, ConfigError, TokenMissingError) as error:
        landed = f"{item} is landed at {sha}, its record is not carried -- run {COMMAND}"
        return Said("", f"fgraph: error: {error} -- {landed}\n", NOT_CARRIED), False
    return Said(carried_lines(done)), not isinstance(done, LeftOpen)
