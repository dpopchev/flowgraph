"""The release on a main that takes pull requests alone (F-0057#2): its bump commit and the
commits of the record reach the remote main by one record-pull-request, and only then is the tag
made, on the head of main, which is the merge commit of that pull request, and pushed.

Before anything is bumped: a tracker is set; a bump needs the push of the delivery, since fgraph
record push never carries it; under the approver developer it warns and makes nothing (S-0337
builds it), since carry approves its pull request whatever the approver is; and each commit main
holds beyond its remote is one of the record or a bump of the version an earlier run made
(bumped_before), so a rerun makes no second bump. A record-pull-request not merged within its
bound leaves the version bumped and untagged, naming the command that tags it once merged; a
carry or a push of the tag refused after the bump keeps its lines and ends with the status 2.
"""

from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import assert_never

from flowgraph.command.record_pull_request import (
    Carried,
    LeftOpen,
    NothingToCarry,
    OutsideRecordError,
    carried_lines,
    carry,
    judged,
)
from flowgraph.development.branch import MAIN
from flowgraph.development.bump import (
    BumpError,
    Committed,
    bump_release,
    bump_said,
    bumped_before,
)
from flowgraph.development.commit import Said, WorkTree
from flowgraph.development.gate import RunGate
from flowgraph.development.git_command import GitError
from flowgraph.development.release import ReleaseError, TagRelease, released_by_push
from flowgraph.development.release_install import installed_at_release
from flowgraph.development.release_tag import pushed_tag
from flowgraph.record import Config, ConfigError, Now
from flowgraph.record.config_key import DELIVERY_MAIN, DELIVERY_PUSH, TRACKER_NAME
from flowgraph.record.layers import Approver, MainTakes, NotBumped
from flowgraph.status.watch import Wait
from flowgraph.store.store import Store
from flowgraph.tracker.port import OpenTracker, TrackerError
from flowgraph.tracker.token import TokenMissingError

# The status of a release whose carry or push of its tag failed after its bump, as a failed
# install ends.
NOT_CARRIED = 2

# What a release says under the approver developer, whose record-pull-request S-0337 builds.
NOT_YET = (
    f'[WARN] not implemented yet: a release under {DELIVERY_MAIN} = "pull-request" and'
    " development.approver = developer -- nothing is bumped or tagged\n"
)


def _again(tag: str) -> str:
    """The command that takes the release of that tag up again."""
    return f"fgraph release --version {tag}"


def _check_asked(tag: str, config: Config) -> None:
    """Check a release of that tag may carry its record: a tracker is set, and a bump goes with
    the push of the delivery. Raises ReleaseError naming the key, nothing bumped."""
    if config.tracker.name is None:
        raise ReleaseError(
            f'{tag} is not tagged: {DELIVERY_MAIN} = "pull-request" carries the record by a'
            f" record-pull-request in the tracker, and no tracker is set -- set {TRACKER_NAME}"
            " with fgraph config set"
        )
    if not config.delivery.push and not isinstance(config.delivery.bump, NotBumped):
        raise ReleaseError(
            f'{tag} is not tagged: {DELIVERY_MAIN} = "pull-request" carries a bump commit by a'
            f" record-pull-request alone, and {DELIVERY_PUSH} is false -- run fgraph config set"
            f" {DELIVERY_PUSH} true"
        )


def _allowed(
    tag: str, work_tree: WorkTree, record: Path, config: Config, run_step: RunGate
) -> frozenset[str]:
    """The commits main holds beyond its remote that are a bump of that tag an earlier run made;
    raises ReleaseError naming each other commit outside the record, nothing bumped."""
    commits = work_tree.landing.ahead(MAIN)
    earlier = bumped_before(commits, tag, config.delivery.bump, work_tree, run_step)
    inside = record.resolve().relative_to(work_tree.path.resolve()).as_posix()
    try:
        judged(commits, inside, earlier)
    except OutsideRecordError as error:
        raise ReleaseError(f"{tag} is not tagged, nothing is bumped: {error}") from error
    return earlier


def released_by_pull_request(
    tag: str,
    verified: str,
    work_tree: WorkTree,
    store: Store,
    record: Path,
    config: Config,
    run_step: RunGate,
    *,
    open_tracker: OpenTracker,
    now: Now,
    wait: Wait,
) -> Said:
    """Bump, carry the bump and the record by one record-pull-request, then tag the head of
    main, push the tag and install; what fgraph says.

    With the push off and no bump it is released_by_push, which pushes nothing. Raises
    ReleaseError for a refusal before the bump, as _check_asked and _allowed, or a bump refused,
    and GitError when git refuses the tag; a carry or a push of the tag refused is said on the
    error output with the status 2, the lines said before kept.
    """
    _check_asked(tag, config)
    if not config.delivery.push:
        return released_by_push(tag, verified, work_tree, store, record, config, run_step)
    if config.development.approver is Approver.DEVELOPER:
        return Said("", NOT_YET)
    earlier = _allowed(tag, work_tree, record, config, run_step)
    try:
        bumped = bump_release(config.delivery.bump, work_tree, tag, run_step)
    except BumpError as error:
        raise ReleaseError(str(error)) from error
    said = bump_said(bumped)
    allowed = earlier | ({bumped.commit} if isinstance(bumped, Committed) else frozenset())
    held = (work_tree, record, config, open_tracker, now, wait)
    try:
        done = carry(*held, allowed)
    except (GitError, TrackerError, OutsideRecordError, ConfigError, TokenMissingError) as error:
        left = f"{tag} is not tagged -- run {_again(tag)} again"
        return Said(said, f"fgraph: error: {error} -- {left}\n", NOT_CARRIED)
    match done:
        case LeftOpen(count, url, policy):
            waits = f"{count} commit{'' if count == 1 else 's'} wait{'s' if count == 1 else ''}"
            return Said(
                f"{said}{policy}the record-pull-request {url} is open: {waits} for its merge --"
                f" {tag} is not tagged, run {_again(tag)} again once it is merged\n"
            )
        case Carried():
            said += carried_lines(done)
        case NothingToCarry():
            pass
        case _ as unreachable:
            assert_never(unreachable)
    steps = work_tree.release
    sha = steps.make_tag(tag, f"release {tag}", MAIN)
    said += f"tagged {tag} at {sha}\n"
    try:
        lines = f"{said}{pushed_tag(steps, tag, sha, config)}{verified}"
    except GitError as error:
        return Said(said, f"fgraph: error: {error}\n", NOT_CARRIED)
    installed = installed_at_release(tag, work_tree, run_step, store, record, config)
    return replace(installed, out=lines + installed.out)


def tags_by(config: Config, open_tracker: OpenTracker, now: Now, wait: Wait) -> TagRelease:
    """How a release under that configuration is made once its tag is computed."""
    if config.delivery.main is not MainTakes.PULL_REQUEST:
        return released_by_push
    return partial(released_by_pull_request, open_tracker=open_tracker, now=now, wait=wait)
