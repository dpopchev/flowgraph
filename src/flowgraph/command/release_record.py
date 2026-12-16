"""The release on a main that takes pull requests alone (F-0057#2): its bump commit and the
commits of the record reach the remote main by one record-pull-request, and only then is the tag
made, on the head of main, which is the merge commit of that pull request, and pushed.
"""

from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import assert_never

from flowgraph.command.record_pull_request import (
    Carried,
    LeftOpen,
    NothingToCarry,
    carried_lines,
    carry,
)
from flowgraph.development.branch import MAIN
from flowgraph.development.bump import BumpError, Committed, bump_release, bump_said
from flowgraph.development.commit import Said, WorkTree
from flowgraph.development.gate import RunGate
from flowgraph.development.release import ReleaseError, TagRelease, released_by_push
from flowgraph.development.release_install import installed_at_release
from flowgraph.development.release_tag import pushed_tag
from flowgraph.record import Config, Now
from flowgraph.record.layers import MainTakes
from flowgraph.status.watch import Wait
from flowgraph.store.store import Store
from flowgraph.tracker.port import OpenTracker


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

    With the push off it is released_by_push, which pushes nothing. Raises ReleaseError for a
    bump refused, and what carry raises.
    """
    if not config.delivery.push:
        return released_by_push(tag, verified, work_tree, store, record, config, run_step)
    try:
        bumped = bump_release(config.delivery.bump, work_tree, tag, run_step)
    except BumpError as error:
        raise ReleaseError(str(error)) from error
    said = bump_said(bumped)
    allowed = frozenset({bumped.commit} if isinstance(bumped, Committed) else ())
    done = carry(work_tree, record, config, open_tracker, now, wait, allowed)
    match done:
        case LeftOpen():
            return Said(said + carried_lines(done))
        case Carried():
            said += carried_lines(done)
        case NothingToCarry():
            pass
        case _ as unreachable:
            assert_never(unreachable)
    steps = work_tree.release
    sha = steps.make_tag(tag, f"release {tag}", MAIN)
    lines = f"{said}tagged {tag} at {sha}\n{pushed_tag(steps, tag, sha, config)}{verified}"
    installed = installed_at_release(tag, work_tree, run_step, store, record, config)
    return replace(installed, out=lines + installed.out)


def tags_by(config: Config, open_tracker: OpenTracker, now: Now, wait: Wait) -> TagRelease:
    """How a release under that configuration is made once its tag is computed."""
    if config.delivery.main is not MainTakes.PULL_REQUEST:
        return released_by_push
    return partial(released_by_pull_request, open_tracker=open_tracker, now=now, wait=wait)
