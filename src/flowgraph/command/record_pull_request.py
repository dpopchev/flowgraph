"""The record-pull-request: the commits of the record that main holds beyond its remote, carried
to the remote main by one pull request, for a main that takes pull requests alone (F-0057#2).

The parts a command calls: tracked_record opens the tracker the pull request is opened in, carry
brings the commits there and answers what it did, carried_lines says it. Run on main.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import assert_never

from flowgraph.command.land_pull import approved, found, settled
from flowgraph.command.land_tracked import Tracked, called
from flowgraph.development.branch import MAIN
from flowgraph.development.commit import WorkTree
from flowgraph.development.git_command import GitError
from flowgraph.development.steps import CommitAhead
from flowgraph.record import Config, Now
from flowgraph.record.layers import Approver
from flowgraph.status.watch import Wait
from flowgraph.tracker.port import (
    Abandoned,
    Active,
    Completed,
    MergeKind,
    OpenTracker,
    PullRequestAsked,
    TrackerError,
)
from flowgraph.tracker.push import access_of
from flowgraph.tracker.repository import repository_of
from flowgraph.tracker.token import read_token

# The command that carries them, as its lines name it.
COMMAND = "fgraph record push"

# The branch of the remote main is pushed to, the source of every record-pull-request.
RECORD_BRANCH = "fgraph/record"

# The title of a record-pull-request.
TITLE = "fgraph: the commits of the record"

# The wait for its merge: a read every WAIT_INTERVAL seconds, at most WAIT_READS reads, for no
# longer than WAIT_BOUND seconds; about 5 minutes (F-0057#2), apart from the 10 s of a landing.
WAIT_BOUND = 300
WAIT_INTERVAL = 10
WAIT_READS = 30

# What a carry says of the record-pull-request left to the developer, who approves landings.
FOR_THE_DEVELOPER = (
    "merge the record-pull-request {url} with a merge commit: a squash or a rebase leaves main"
    " holding its commits, which the next record-pull-request carries again\n"
)


@dataclass(frozen=True)
class Carried:
    """The commits of the record carried: how many, the record-pull-request that carried them,
    and the short sha of its merge commit, which main holds."""

    count: int
    url: str
    merge: str


@dataclass(frozen=True)
class NothingToCarry:
    """Main holds no commit its remote lacks: no pull request is opened, no tracker either."""


@dataclass(frozen=True)
class LeftOpen:
    """A record-pull-request not merged yet: how many commits wait in it, its url, and the lines
    said of a policy that refused its approval or its completion."""

    count: int
    url: str
    said: str = ""


# What a carry did, by its answer.
Carry = Carried | NothingToCarry | LeftOpen

# The one value of nothing carried.
NOTHING = NothingToCarry()


class OutsideRecordError(Exception):
    """Commits main holds beyond its remote that change a file outside the record: one line
    each, naming the commit, its subject and those files; nothing is pushed."""


def judged(
    commits: Sequence[CommitAhead], inside: str, allowed: frozenset[str] = frozenset()
) -> None:
    """Check each commit changes files under the folder `inside` alone, a path from the top.

    A commit whose sha is allowed passes whatever it changes, as the bump commit of a release
    will. A merge of the catch-up changes none of its own and passes. Raises OutsideRecordError
    with one line per commit refused, in the order given.
    """
    folder = f"{inside.rstrip('/')}/"
    lines = [
        f"{COMMAND} carries the commits of the record alone: {each.sha[:7]} {each.subject}"
        f" changes {', '.join(paths)} -- nothing is pushed and no record-pull-request is opened"
        for each in commits
        if each.sha not in allowed
        for paths in [[path for path in each.files if not path.startswith(folder)]]
        if paths
    ]
    if lines:
        raise OutsideRecordError("\n".join(lines))


def written(commits: Sequence[CommitAhead]) -> int:
    """How many of the commits change a file: a commit that changes none, as the merge of a
    catch-up does, is carried and not counted. judged reads every commit."""
    return sum(1 for each in commits if each.files)


def tracked_record(config: Config, work_tree: WorkTree, open_tracker: OpenTracker) -> Tracked:
    """The tracker a record-pull-request is opened in, linked to no work item.

    The token is read and the tracker opened here. Raises ConfigError for a key of the tracker
    unset, TokenMissingError for a token file missing, TrackerError for a tracker that cannot be
    opened or a remote of no repository of Azure DevOps, GitError for a main that tracks none.
    """
    port = open_tracker(access_of(config.tracker, read_token))
    repository = repository_of(work_tree.landing.remote_url(MAIN))
    approves = config.development.approver is Approver.AGENT
    return Tracked(config.tracker, port, repository, TITLE, None, approves)


def _caught_up(pull: Completed, work_tree: WorkTree) -> str:
    """The short sha of the merge commit of the record-pull-request, main caught up to hold it.

    Raises GitError when git refuses the catch-up, or when main, caught up, lacks the commit.
    """
    work_tree.landing.catch_up(MAIN)
    if not work_tree.holds_in(MAIN, pull.merge_commit):
        raise GitError(
            f"{MAIN} does not hold {pull.merge_commit}, the merge of the record-pull-request"
            f" {pull.url}, once caught up with its remote"
        )
    return work_tree.short_sha(pull.merge_commit)


def carry(
    work_tree: WorkTree,
    record: Path,
    config: Config,
    open_tracker: OpenTracker,
    now: Now,
    wait: Wait,
    allowed: frozenset[str] = frozenset(),
) -> Carry:
    """Carry the commits main holds beyond its remote to the remote main by a record-pull-request.

    Nothing is opened when main holds none, the tracker neither; one that changes a file outside
    the record folder is refused by judged, before the tracker is opened, unless its sha is
    allowed, as the bump commit of a release is. Else, in order: main
    caught up, main pushed to the branch fgraph/record of the remote, the pull request to main
    opened, approved, completed with a merge commit and read again until merged, and main caught
    up again. A record-pull-request still open is taken up, no second one opened: the push brings
    the later commits to it. It is read again every WAIT_INTERVAL seconds, at most WAIT_READS
    times and until WAIT_BOUND seconds of now have passed, a completion a policy refused asked
    again before each read; past that it is left open. Under approver developer it is opened or
    taken up and left open at once, with the line that asks for a merge commit: nothing is
    approved, completed or waited for, as the merge of the developer is the approval. Raises
    GitError when git refuses a step, saying fgraph/record is not pushed for its push,
    TrackerError when the tracker refuses a call
    or holds the record-pull-request abandoned, which is reactivated and never replaced, before
    anything is pushed, and as tracked_record.
    """
    commits = work_tree.landing.ahead(MAIN)
    if not commits:
        return NOTHING
    judged(commits, record.resolve().relative_to(work_tree.path.resolve()).as_posix(), allowed)
    tracked = tracked_record(config, work_tree, open_tracker)
    work_tree.landing.catch_up(MAIN)
    held = found(RECORD_BRANCH, tracked)
    if isinstance(held, Abandoned):
        raise TrackerError(
            f"the record-pull-request {held.url} is abandoned -- reactivate it and run"
            f" {COMMAND} again"
        )
    _pushed(work_tree)
    if isinstance(held, Active):  # read again: the push moved its last source commit
        held = found(RECORD_BRANCH, tracked)
    active = held if isinstance(held, Active) else _opened(tracked)
    if not tracked.approves:  # the merge of the developer is the approval: nothing is waited for
        return LeftOpen(written(commits), active.url, FOR_THE_DEVELOPER.format(url=active.url))
    said, done = approved(active, tracked, MergeKind.MERGE_COMMIT)
    again = partial(approved, active, tracked, MergeKind.MERGE_COMMIT)
    asked = (RECORD_BRANCH, tracked, now, wait, WAIT_BOUND, WAIT_INTERVAL, WAIT_READS)
    pull = settled(*asked) if done else settled(*asked, again)
    if isinstance(pull, Completed):
        return Carried(written(commits), pull.url, _caught_up(pull, work_tree))
    return LeftOpen(written(commits), active.url, "" if done else said)


def _pushed(work_tree: WorkTree) -> None:
    """Push main to the branch of the record on its remote.

    Raises GitError with the words of git, saying the branch is not pushed and no
    record-pull-request is opened.
    """
    try:
        work_tree.landing.push_to(MAIN, RECORD_BRANCH)
    except GitError as error:
        raise GitError(
            f"{error} -- {RECORD_BRANCH} is not pushed and no record-pull-request is opened"
        ) from error


def _opened(tracked: Tracked) -> Active:
    """Open the record-pull-request from the branch of the record to main, linked to no work
    item; raises TrackerError when the tracker refuses it."""
    asked = PullRequestAsked(tracked.repository, RECORD_BRANCH, MAIN, TITLE, None)
    return called(tracked, partial(tracked.port.open_pull_request, asked))


def _commits(count: int) -> str:
    """The count of commits of the record, as a line says it."""
    return f"{count} commit{'' if count == 1 else 's'} of the record"


def carried_lines(carried: Carry) -> str:
    """The lines a carry says: one, but for the lines of a policy before the one of an open pull."""
    match carried:
        case Carried(count, url, merge):
            by = f"by its record-pull-request {url} at {merge}"
            return f"carried {_commits(count)} to {MAIN} {by}\n"
        case NothingToCarry():
            return f"nothing to carry: {MAIN} holds no commit its remote lacks\n"
        case LeftOpen(count, url, said):
            waits = "waits" if count == 1 else "wait"
            return (
                f"{said}the record-pull-request {url} is open: {_commits(count)} {waits} for its"
                " merge -- run fgraph record push again once it is merged\n"
            )
        case _ as unreachable:
            assert_never(unreachable)
