"""The release of the trunk: the next v* tag made on the head of main, annotated, and printed.

`fgraph release` takes the git steps a developer ran by hand: the tag of the release and its
push. The version is the next minor when a Story or a Bug was completed since the last v* tag,
else the next patch, and v0.1.0 when there is no tag (flowgraph.development.version); one asked
for by --version is tagged in its place. With none of --yes, --patch, --minor and --version the
release only prints its plan and tags nothing; --yes tags the version computed, --patch or
--minor the next of that bump. A tag is never moved or deleted: one that exists is
refused, and so is a version below the last tag; so is a release with nothing completed since
the last tag, unless --patch or --version tags the commits on main since it (_commits_alone),
and one while a Story, a Bug or an Upkeep completed since it holds no answer of
`fgraph verify`, each one named; a Story whose When opens with the command that tags is let
through (release_since.release_stories): the release says after the tag that it is verified on
its run and the command that keeps the answer, and writes none; the plan and that run name each
one an earlier release let through with no answer (release_since.earlier_said).

A work item is completed since the last tag unless that tag holds it: by the commit it names,
which the tag holds when it is on that commit or after it, so a work item landed just before the
tag is held by it; a work item that names no commit, as one completed with the development off,
or a commit git does not know, is held when it was completed by the time the tag was made.

`[delivery] bump`, when set, is run after the version is computed and before the tag, at the top
of the work tree of main, with `{version}` put in place (flowgraph.development.bump): what it
changes is committed, and the tag is made on that commit. A command that fails leaves no commit
and no tag. A tag made by a landing is not bumped.

`[delivery] install`, when set, is run last, after the tag and its push
(flowgraph.development.install); a command that fails undoes nothing. A pass is kept once for
the tag, as releases/TAG.toml, committed on main and pushed under the push
(flowgraph.development.release_install).

`[delivery] push` pushes the tag to the remote main tracks once it is made: a push that fails
leaves the tag as it is, since a tag is never deleted. Main is pushed before the tag, so the
remote holds the commit the tag names: at once when the bump made a commit, else when it holds
commits the remote main lacks, read after a fetch (_main_pushed); a refusal there makes no tag.
Under `[delivery] main = "pull-request"` the caller gives the tail of the release that carries
the bump by a record-pull-request in place of that push (tag_release).

A landing tags main too: flowgraph.development.release_tag.
"""

from collections.abc import Callable
from pathlib import Path

from flowgraph.development.approval import release_held
from flowgraph.development.branch import MAIN
from flowgraph.development.bump import BumpError, Committed, bump_release, bump_said, no_step
from flowgraph.development.commit import OpenGit, ReleaseSteps, Said, WorkTree
from flowgraph.development.delivery import release_unpushed
from flowgraph.development.gate import RunGate
from flowgraph.development.git import GitError
from flowgraph.development.on_main import check_on_main
from flowgraph.development.release_install import installed_at_release
from flowgraph.development.release_since import (
    completed_since,
    earlier_said,
    not_verified,
    plan,
    release_stories,
    unverified_ids,
    verified_by_release,
)
from flowgraph.development.release_tag import RELEASE_TAGS, pushed_or_refused
from flowgraph.development.version import (
    Bump,
    Version,
    bump_of,
    last_version,
    make_version,
    next_version,
    version_text,
)
from flowgraph.record import Config
from flowgraph.store.store import Store

# The status of a release whose tag git refused to push.
NOT_PUSHED = 2


class ReleaseError(Exception):
    """A release refused: outside a git work tree, of a tag that exists, of nothing new, or of
    work that holds no answer."""


class UnverifiedError(ReleaseError):
    """A release refused while a work item completed since the last tag holds no answer."""


def _nothing_since(last: Version | None) -> str:
    """What a release with nothing completed since the last tag says."""
    since = "" if last is None else f" since {version_text(last)}"
    return f"nothing is completed{since}: no release -- complete a work item first"


def _below(named: Version, last: Version) -> str:
    """What a release says of a version asked for that is below the last tag."""
    return (
        f"{version_text(named)} is below {version_text(last)}, the last tag -- "
        "name a version above it with --version"
    )


def _commits_alone(
    last: Version | None, named: Version | None, bump_asked: Bump | None, steps: ReleaseSteps
) -> bool:
    """Whether a release of commits alone is asked for: a patch or a version, with a tag and a
    commit on main since it, and no work item completed since it."""
    if last is None or (named is None and bump_asked is not Bump.PATCH):
        return False
    return steps.commits_since(version_text(last)) > 0


def _bumped(work_tree: WorkTree, tag: str, config: Config, run_step: RunGate) -> tuple[str, bool]:
    """Run the bump of the delivery; the line it says, and whether it made a commit."""
    try:
        bumped = bump_release(config.delivery.bump, work_tree, tag, run_step)
    except BumpError as error:
        raise ReleaseError(str(error)) from error
    return bump_said(bumped), isinstance(bumped, Committed)


def _check_tracked(work_tree: WorkTree, tag: str, config: Config) -> None:
    """Under the push, before the bump, check main tracks a remote; raises GitError if not."""
    if not config.delivery.push:
        return
    try:
        work_tree.landing.upstream(MAIN)
    except GitError as error:
        raise release_unpushed(tag, error, work_tree, config) from error


def _main_pushed(work_tree: WorkTree, tag: str, config: Config, committed: bool) -> str:
    """Push main before the tag under the push of the delivery; the line that says so.

    A bump that made a commit pushes it at once. Otherwise the remote main is fetched and main is
    pushed only when it holds commits the remote lacks, so a main the remote holds says nothing
    and a main behind it is tagged as it is. Raises GitError (release_unpushed) saying main is
    not pushed and the tag is not made, when main tracks no branch or git refuses the push.
    """
    if not config.delivery.push:
        return ""
    try:
        if not committed and not work_tree.landing.ahead(MAIN):
            return ""
        remote = work_tree.landing.push(MAIN)
    except GitError as error:
        raise release_unpushed(tag, error, work_tree, config) from error
    return f"pushed {MAIN} to {remote}\n"


# What makes a release once its tag is computed, given the tag, the lines of the work items it
# verifies, the work tree, the store, the record, the configuration and the runner of commands;
# what fgraph says. Raises ReleaseError and GitError, as release_trunk.
TagRelease = Callable[[str, str, WorkTree, Store, Path, Config, RunGate], Said]


def released_by_push(
    tag: str,
    verified: str,
    work_tree: WorkTree,
    store: Store,
    record: Path,
    config: Config,
    run_step: RunGate,
) -> Said:
    """Bump, tag the head of main, push under the delivery and install; what fgraph says.

    A push of the tag git refuses is the error line, after the install, with the status 2.
    """
    _check_tracked(work_tree, tag, config)
    bumped, committed = _bumped(work_tree, tag, config, run_step)
    try:
        bumped += _main_pushed(work_tree, tag, config, committed)
    except GitError as error:
        return Said(bumped, f"fgraph: error: {error}\n", NOT_PUSHED)
    steps = work_tree.release
    sha = steps.make_tag(tag, f"release {tag}", MAIN)
    pushed, refused = pushed_or_refused(steps, tag, sha, config)
    lines = f"{bumped}tagged {tag} at {sha}\n{pushed}{verified}"
    installed = installed_at_release(
        tag, work_tree, run_step, store, record, config, tag_pushed=not refused
    )
    return Said(
        lines + installed.out,
        installed.warning + refused,
        max(installed.status, NOT_PUSHED if refused else 0),
    )


def release_trunk(
    asked: str | None,
    store: Store,
    record: Path,
    open_git: OpenGit,
    config: Config,
    *,
    bump_asked: Bump | None = None,
    yes: bool = False,
    run_step: RunGate = no_step,
    tag_release: TagRelease = released_by_push,
) -> Said:
    """Tag the head of main with its next version, annotated; what fgraph says of the release.

    The version asked for is tagged in place of the next one, and so is the next one of the bump
    asked for; with none of them and no `yes`, the plan is returned: the version, why and the
    flags that tag it, the refusals made first, nothing tagged, bumped, installed or pushed.
    Raises ReleaseError when the record is outside a git work tree, when the version asked for is
    tagged already or below the last tag, when nothing is completed since the last tag, a patch or
    a version of the commits on main since it aside, and, as UnverifiedError, when a Story, a Bug
    or an Upkeep completed since it holds no answer of `fgraph verify`, a version asked for
    included;
    VersionError when the version asked for is none;
    NotOnMainError when the work tree of the record is not on main, as a start does; and
    GitError when git refuses a step. With the push of the delivery on, the tag is pushed to the
    remote main tracks once it is made: a push git refuses says the tag is made and not pushed.
    With `delivery.bump` set, the command runs through run_step with the version computed, before
    the tag, and its changes are committed: the tag is made on that commit, and main is pushed
    before it under the push when the bump made one. A bump refused is a ReleaseError, no tag.
    With `delivery.install` set, its command runs last, through run_step, after the tag and its
    push: a failure leaves the tag, with the status 2 and a warning; a pass is kept for the tag.
    Once the tag is computed, tag_release makes the release, released_by_push unless given.
    """
    work_tree = open_git(record)
    if work_tree is None:
        raise ReleaseError(f"fgraph release tags {MAIN}: {record} is not inside a git work tree")
    check_on_main("fgraph release", "runs", record, lambda _: work_tree)
    steps = work_tree.release
    tags = steps.find_tags(RELEASE_TAGS)
    last = last_version(tags)
    named = None if asked is None else make_version(asked)
    if named is not None and version_text(named) in tags:
        tagged = f"{version_text(named)} is tagged already: a tag is never moved or deleted"
        raise ReleaseError(f"{tagged} -- name another with --version")
    if named is not None and last is not None and named < last:
        raise ReleaseError(_below(named, last))
    since = completed_since(store, last, steps)
    bump = bump_of([kind for kind, _ in since])
    if bump is None:
        if not _commits_alone(last, named, bump_asked, steps):
            raise ReleaseError(_nothing_since(last))
        bump = Bump.PATCH
    by_release = release_stories(since, store)
    if unverified := unverified_ids(since, by_release):
        raise UnverifiedError(not_verified(unverified, last))
    earlier = earlier_said(store, since)
    tag = version_text(next_version(last, bump_asked or bump) if named is None else named)
    if named is None and bump_asked is None and not yes:
        return plan(tag, bump, since, release_held(config), earlier)
    verified = verified_by_release(by_release, tag) + earlier
    return tag_release(tag, verified, work_tree, store, record, config, run_step)
