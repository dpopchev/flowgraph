"""The pull request of a landing or a carry, approved, completed and read again until merged.

Two waits share `settled`: the short one of a landing after a completion the tracker accepted and
queues, a read each second for 10 s (B-0172#1), and the long one, a read every 10 s for about 5
minutes (F-0057#2), of fgraph record push and of a landing held by a required build (B-0227#1).
"""

from collections.abc import Callable
from datetime import timedelta
from functools import partial
from typing import NamedTuple

from flowgraph.command.land_tracked import Tracked, called
from flowgraph.record import Now
from flowgraph.status.watch import Wait
from flowgraph.tracker.port import (
    Active,
    Completed,
    MergeKind,
    Policy,
    PolicyRefusedError,
    PullRequest,
)

# The wait after a completion the tracker queues: a read each second, 10 s, 10 reads.
SETTLE_BOUND = 10
SETTLE_INTERVAL = 1
SETTLE_READS = 10

# The wait for the merge of a pull request a build holds: a read every WAIT_INTERVAL seconds, at
# most WAIT_READS reads, for no longer than WAIT_BOUND seconds; about 5 minutes (F-0057#2).
WAIT_BOUND = 300
WAIT_INTERVAL = 10
WAIT_READS = 30

# What a landing says of a pull request it completed, and of a policy that refused it.
COMPLETED = "completed its pull request\n"
REFUSED = "its {what} was refused by a policy of the repository: {message}\n"

# What a landing says of a work item whose pull request a refusal holds, by what it waits for:
# each ends on a condition that comes true, after which fgraph land completes the pull request.
UNTIL = {
    Policy.BUILD_PENDING: (
        "{id} is not completed: the build the repository requires of its pull request has not"
        " succeeded yet -- run fgraph land {id} again once it has succeeded\n"
    ),
    Policy.BUILD_FAILED: (
        "{id} is not completed: the build the repository requires of its pull request failed"
        " -- run fgraph land {id} again once it has succeeded\n"
    ),
    Policy.REVIEW: (
        "{id} is not completed: its pull request needs a review the repository requires"
        " -- run fgraph land {id} again once a reviewer has approved it\n"
    ),
    Policy.OTHER: (
        "{id} is not completed: a policy of the repository holds its pull request"
        " -- run fgraph land {id} again once the policy is met\n"
    ),
}


class Approval(NamedTuple):
    """What approving and completing a pull request did: the lines said, whether both were done
    and, when one was refused, what the policy that refused it waits for."""

    said: str
    done: bool
    policy: Policy | None = None


class Held(NamedTuple):
    """What the wait for a build ended on: the last read of the pull request, what the last
    refusal waits for and whether a completion of this run was taken."""

    pull: PullRequest | None
    policy: Policy
    taken: bool


def found(branch: str, tracked: Tracked) -> PullRequest | None:
    """The latest pull request of the branch in the tracker; None when it has none.

    Raises TrackerError when the tracker refuses the find, a token refused naming its key.
    """
    return called(tracked, partial(tracked.port.find_pull_request, tracked.repository, branch))


def _goes_on() -> bool:
    """What is asked of the tracker before a read again: nothing, and go on."""
    return True


def settled(
    branch: str,
    tracked: Tracked,
    now: Now,
    wait: Wait,
    bound: float,
    interval: float,
    reads: int,
    ask: Callable[[], bool] = _goes_on,
) -> PullRequest | None:
    """The pull request read again each interval of wait until merged, at most that many reads
    and until bound seconds of now have passed; the last read. ask runs before each read again,
    as the completion a policy refused is asked again, and answers whether to go on: one that
    answers False ends the wait after that read."""
    start = now()
    pull = found(branch, tracked)
    for _ in range(reads - 1):
        if isinstance(pull, Completed) or now() - start >= timedelta(seconds=bound):
            break
        wait(interval)
        goes_on = ask()
        pull = found(branch, tracked)
        if not goes_on:
            break
    return pull


def approved(active: Active, tracked: Tracked, kind: MergeKind) -> Approval:
    """Approve the pull request as the owner of the token, then complete it as the kind of merge
    asks; the lines said, whether both were done and what a refusal waits for. A landing asks the
    default of the repository (S-0283).

    A refusal of a policy of the repository is said, naming which, and stops there. Raises
    TrackerError when the tracker refuses a call otherwise, its token refused naming its key.
    """
    repository = tracked.repository
    try:
        called(tracked, partial(tracked.port.approve_pull_request, repository, active))
    except PolicyRefusedError as refused:
        return Approval(REFUSED.format(what="approval", message=refused), False, refused.policy)
    try:
        called(tracked, partial(tracked.port.complete_pull_request, repository, active, kind))
    except PolicyRefusedError as refused:
        lines = "approved its pull request\n" + REFUSED.format(what="completion", message=refused)
        return Approval(lines, False, refused.policy)
    return Approval("approved its pull request\n" + COMPLETED, True)


def held_build(
    branch: str, tracked: Tracked, active: Active, now: Now, wait: Wait, kind: MergeKind
) -> Held:
    """Read the pull request of a completion a required build holds every WAIT_INTERVAL seconds,
    for at most WAIT_READS reads and WAIT_BOUND seconds, the approval and the completion asked
    again before each read until one is taken. The wait ends at once on a refusal that waits for
    no build, as a build that failed does."""
    last = [Policy.BUILD_PENDING]
    taken = [False]

    def again() -> bool:
        if taken[0]:
            return True
        approval = approved(active, tracked, kind)
        taken[0] = approval.done
        last[0] = approval.policy or last[0]
        return approval.done or approval.policy is Policy.BUILD_PENDING

    pull = settled(branch, tracked, now, wait, WAIT_BOUND, WAIT_INTERVAL, WAIT_READS, again)
    return Held(pull, last[0], taken[0])
