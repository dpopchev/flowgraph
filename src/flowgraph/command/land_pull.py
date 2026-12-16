"""The landing through a pull request in the tracker: the pull request opened, then waited for.

Under `[development] merge = "pull-request"` with the tracker set, the merge of the pull request
in the tracker is the approval (S-0282#1): the first landing publishes the branch and opens its
pull request, linked to the counterpart of the work item, and the work item stays in progress;
run again while it is open, it says so and opens none; run once it is merged, main is caught up
with its remote (the remote main merged into it) and the work item lands at the merge commit.
Without a tracker, the branch is published and the command that opens it is named
(`flowgraph.development.delivery`).
"""

from collections.abc import Callable
from datetime import timedelta
from functools import partial
from typing import assert_never

from flowgraph.command.land_checks import Landing
from flowgraph.command.land_tracked import Tracked, called
from flowgraph.development import delivery
from flowgraph.development.branch import MAIN
from flowgraph.development.commit import WorkTree
from flowgraph.development.git_command import GitError
from flowgraph.development.way import LandError
from flowgraph.record import Config, Merge, Now
from flowgraph.record.layers import Approver
from flowgraph.status.watch import Wait
from flowgraph.tracker.port import (
    Abandoned,
    Active,
    Completed,
    ExternalName,
    MergeKind,
    OpenTracker,
    PolicyRefusedError,
    PullRequest,
    PullRequestAsked,
)
from flowgraph.tracker.push import access_of
from flowgraph.tracker.repository import repository_of
from flowgraph.tracker.token import read_token
from flowgraph.work_item import WorkItemId, work_item_id_text

SETTLE_BOUND = 10
SETTLE_INTERVAL = 1
SETTLE_READS = 10

# What a landing that opened its pull request says of the work item.
WAITS = (
    "{id} is not completed: it waits for the merge of its pull request"
    " -- run fgraph land {id} again once it is merged\n"
)
# What a landing says of a pull request it completed, and of a policy that refused it.
COMPLETED = "completed its pull request\n"
REFUSED = "its {what} was refused by a policy of the repository: {message}\n"


def _linked(text: str, name: str | None) -> ExternalName:
    """The external name the pull request is linked to; raises LandError when there is none."""
    if name is None:
        raise LandError(
            f"{text} cannot land through a pull request: it has no counterpart in the tracker"
            f" -- run fgraph tracker push first"
        )
    return ExternalName(name)


def tracked(
    item_id: WorkItemId, landing: Landing, config: Config, open_tracker: OpenTracker | None
) -> Tracked | None:
    """The tracker a landing through a pull request opens it in; None when it opens none there.

    None unless the merge is pull-request, the tracker is set and open_tracker is given. The
    counterpart, the token, the tracker and the repository are read here, before anything is
    merged or published; the name of the counterpart is read where the Tasks of the work item
    are written, its worktree when it has one (B-0162). Raises LandError for a work item with
    no counterpart, ConfigError for a key of the tracker unset, TokenMissingError for a token
    file missing, TrackerError for a tracker that cannot be opened or a remote of no repository
    of Azure DevOps, GitError for a main that tracks none.
    """
    tracker = config.tracker
    if config.development.merge is not Merge.PULL_REQUEST or tracker.name is None:
        return None
    if open_tracker is None:
        return None
    text = work_item_id_text(item_id)
    item = (landing.store.load_written or landing.store.load_work_item)(item_id)
    linked = _linked(text, item.external_name)
    port = open_tracker(access_of(tracker, read_token))
    repository = repository_of(landing.work_tree.landing.remote_url(MAIN))
    approves = config.development.approver is Approver.AGENT
    return Tracked(tracker, port, repository, f"{text} {item.title}", linked, approves)


def found(branch: str, tracked: Tracked | None) -> PullRequest | None:
    """The latest pull request of the branch in the tracker; None when it has none, or no tracker.

    Raises TrackerError when the tracker refuses the find, a token refused naming its key.
    """
    if tracked is None:
        return None
    return called(tracked, partial(tracked.port.find_pull_request, tracked.repository, branch))


def waiting(text: str, pull: PullRequest | None, approves: bool = False) -> str | None:
    """The line of a landing whose pull request is open; None for one merged or none, and for
    one open under approver agent, which the landing goes on to approve and complete.

    Raises LandError naming a pull request abandoned, which is reactivated, never replaced.
    """
    match pull:
        case Active(_, _, _) if approves:
            return None
        case Active(url, _, _):
            return f"its pull request {url} is open: {text} waits for its merge\n"
        case Abandoned(url):
            raise LandError(
                f"{text} cannot land: its pull request {url} is abandoned"
                f" -- reactivate it and run fgraph land {text} again"
            )
        case None | Completed():
            return None
        case _ as unreachable:
            assert_never(unreachable)


def merged_at(text: str, pull: PullRequest | None, work_tree: WorkTree) -> str | None:
    """The short sha of the merge commit of a pull request merged, main caught up to hold it.

    Caught up means the remote main merged into main, a fast-forward when it can be one.

    None, with nothing fetched, for a pull request that is not merged or none. Raises GitError
    when git refuses the catch up, and LandError when main, caught up, does not hold the commit.
    """
    match pull:
        case Completed(url, commit):
            work_tree.landing.catch_up(MAIN)
            if not work_tree.holds_in(MAIN, commit):
                raise LandError(
                    f"{text} cannot land: {MAIN} does not hold {commit}, the merge of its pull"
                    f" request {url}, once caught up with its remote"
                )
            return work_tree.short_sha(commit)
        case None | Active() | Abandoned():
            return None
        case _ as unreachable:
            assert_never(unreachable)


def _published(text: str, branch: str, landing: Landing) -> str:
    """Publish the branch to the remote main tracks; the name of that remote.

    Raises GitError saying the branch is not pushed and the work item is not landed.
    """
    try:
        return landing.work_tree.landing.publish(branch, MAIN)
    except GitError as error:
        raise GitError(f"{error} -- {branch} is not pushed, {text} is not landed") from error


def _asks_nothing() -> None:
    """What is asked of the tracker before a read again: nothing, for a landing."""


def settled(
    branch: str,
    tracked: Tracked,
    now: Now,
    wait: Wait,
    bound: float,
    interval: float,
    reads: int,
    ask: Callable[[], object] = _asks_nothing,
) -> PullRequest | None:
    """The pull request read again each interval of wait until merged, at most that many reads
    and until bound seconds of now have passed; the last read. ask runs before each read again,
    as the completion a policy refused is asked again."""
    start = now()
    pull = found(branch, tracked)
    for _ in range(reads - 1):
        if isinstance(pull, Completed) or now() - start >= timedelta(seconds=bound):
            break
        wait(interval)
        ask()
        pull = found(branch, tracked)
    return pull


def requested(
    text: str,
    branch: str,
    landing: Landing,
    tracked: Tracked | None,
    pull: PullRequest | None,
    now: Now,
    wait: Wait,
) -> tuple[str, PullRequest | None]:
    """Publish the branch of a landing through a pull request while main lacks it; its lines and
    the pull request as the tracker holds it, none without a tracker.

    In the tracker, the pull request is opened once published; under approver agent it is then
    approved, completed and read again by settled. One already open is neither published nor
    opened again. Without a tracker, the command that opens it is named, as delivery.requested
    does. Raises GitError as _published, TrackerError as called.
    """
    if tracked is None:
        return delivery.requested(text, branch, landing.work_tree), None
    if isinstance(pull, Active):
        active, lines = pull, ""
    else:
        remote = _published(text, branch, landing)
        asked = PullRequestAsked(tracked.repository, branch, MAIN, tracked.title, tracked.linked)
        active = called(tracked, partial(tracked.port.open_pull_request, asked))
        lines = f"pushed {branch} to {remote}\nopened its pull request: {active.url}\n"
    if not tracked.approves:
        return lines + WAITS.format(id=text), None
    said, done = approved(active, tracked, MergeKind.REPOSITORY_DEFAULT)
    lines += said
    if not done:
        return lines + WAITS.format(id=text), None
    pull = settled(branch, tracked, now, wait, SETTLE_BOUND, SETTLE_INTERVAL, SETTLE_READS)
    if isinstance(pull, Completed):
        return lines, pull
    unmerged = f"its completion is not yet merged: the pull request {active.url} is open\n"
    return lines + unmerged + WAITS.format(id=text), pull


def approved(active: Active, tracked: Tracked, kind: MergeKind) -> tuple[str, bool]:
    """Approve the pull request as the owner of the token, then complete it as the kind of merge
    asks; the lines said and whether both were done. A landing asks the default of the
    repository (S-0283).

    A refusal of a policy of the repository is said, naming which, and stops there. Raises
    TrackerError when the tracker refuses a call otherwise, its token refused naming its key.
    """
    repository = tracked.repository
    try:
        called(tracked, partial(tracked.port.approve_pull_request, repository, active))
    except PolicyRefusedError as refused:
        return REFUSED.format(what="approval", message=refused), False
    try:
        called(tracked, partial(tracked.port.complete_pull_request, repository, active, kind))
    except PolicyRefusedError as refused:
        lines = "approved its pull request\n" + REFUSED.format(what="completion", message=refused)
        return lines, False
    return "approved its pull request\n" + COMPLETED, True
