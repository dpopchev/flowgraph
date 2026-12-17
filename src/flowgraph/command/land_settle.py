"""The pull request of a landing or a carry, approved, completed and read again until merged.

Two waits share `settled`: the short one of a landing after a completion the tracker accepted and
queues, a read each second for 10 s (B-0172#1), and the long one of fgraph record push, a read
every 10 s for about 5 minutes (F-0057#2).
"""

from collections.abc import Callable
from datetime import timedelta
from functools import partial

from flowgraph.command.land_tracked import Tracked, called
from flowgraph.record import Now
from flowgraph.status.watch import Wait
from flowgraph.tracker.port import (
    Active,
    Completed,
    MergeKind,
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
    answers False ends the wait, the last read kept."""
    start = now()
    pull = found(branch, tracked)
    for _ in range(reads - 1):
        if isinstance(pull, Completed) or now() - start >= timedelta(seconds=bound):
            break
        wait(interval)
        if not ask():
            break
        pull = found(branch, tracked)
    return pull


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
