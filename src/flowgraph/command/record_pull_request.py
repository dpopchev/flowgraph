"""The record-pull-request: the commits of the record that main holds beyond its remote, carried
to the remote main by one pull request, for a main that takes pull requests alone (F-0057#2).

The parts a command calls: tracked_record opens the tracker the pull request is opened in, carry
brings the commits there and answers what it did, carried_lines says it. Run on main.
"""

from dataclasses import dataclass
from functools import partial
from typing import assert_never

from flowgraph.command.land_pull import approved, found, settled
from flowgraph.command.land_tracked import Tracked, called
from flowgraph.development.branch import MAIN
from flowgraph.development.commit import WorkTree
from flowgraph.development.git_command import GitError
from flowgraph.record import Config, Now
from flowgraph.record.layers import Approver
from flowgraph.status.watch import Wait
from flowgraph.tracker.port import Completed, MergeKind, OpenTracker, PullRequestAsked
from flowgraph.tracker.push import access_of
from flowgraph.tracker.repository import repository_of
from flowgraph.tracker.token import read_token

# The branch of the remote main is pushed to, the source of every record-pull-request.
RECORD_BRANCH = "fgraph/record"

# The title of a record-pull-request.
TITLE = "fgraph: the commits of the record"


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
    work_tree: WorkTree, config: Config, open_tracker: OpenTracker, now: Now, wait: Wait
) -> Carry:
    """Carry the commits main holds beyond its remote to the remote main by a record-pull-request.

    Nothing is opened when main holds none, the tracker neither. Else, in order: main caught up,
    main pushed to the branch fgraph/record of the remote, the pull request to main opened,
    approved, completed with a merge commit and read again until merged, and main caught up
    again. Raises GitError when git refuses a step, TrackerError when the tracker refuses a call,
    and as tracked_record.
    """
    commits = work_tree.landing.ahead(MAIN)
    if not commits:
        return NOTHING
    tracked = tracked_record(config, work_tree, open_tracker)
    work_tree.landing.catch_up(MAIN)
    work_tree.landing.push_to(MAIN, RECORD_BRANCH)
    asked = PullRequestAsked(tracked.repository, RECORD_BRANCH, MAIN, TITLE, None)
    active = called(tracked, partial(tracked.port.open_pull_request, asked))
    said, done = approved(active, tracked, MergeKind.MERGE_COMMIT)
    pull = settled(RECORD_BRANCH, tracked, now, wait) if done else found(RECORD_BRANCH, tracked)
    if isinstance(pull, Completed):
        return Carried(len(commits), pull.url, _caught_up(pull, work_tree))
    return LeftOpen(len(commits), active.url, "" if done else said)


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
