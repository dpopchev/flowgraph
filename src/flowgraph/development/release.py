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
its run and the command that keeps the answer, and writes none.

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
leaves the tag as it is, since a tag is never deleted. When the bump made a commit, main is
pushed before the tag, so the remote holds the commit the tag names.

A landing tags main too (`release_landing`), before the write that completes its work item: the
version counts the kinds completed since the last tag and the kind landed, and a tag that holds
the commit of the landing, as a landing taken up finds, is the tag of it and is not made again.
It asks no answer of `fgraph verify`.
"""

from dataclasses import replace
from pathlib import Path
from typing import assert_never

from flowgraph.development.branch import MAIN
from flowgraph.development.bump import BumpError, Committed, bump_release, bump_said, no_step
from flowgraph.development.commit import OpenGit, ReleaseSteps, Said, WorkTree
from flowgraph.development.gate import RunGate
from flowgraph.development.git import GitError
from flowgraph.development.on_main import check_on_main
from flowgraph.development.release_install import installed_at_release
from flowgraph.development.release_since import (
    completed_since,
    kinds_since,
    not_verified,
    plan,
    release_stories,
    unverified_ids,
    verified_by_release,
)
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
from flowgraph.record.layers import TagAt
from flowgraph.store.store import Store
from flowgraph.work_item import Kind

# The tags a release reads and makes.
RELEASE_TAGS = "v*"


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


def _pushed_tag(steps: ReleaseSteps, tag: str, sha: str, config: Config) -> str:
    """Push the tag of the commit under the push of the delivery; the line that names the remote.

    Nothing is said without the push. Raises GitError saying the tag is made and not pushed.
    """
    if not config.delivery.push:
        return ""
    try:
        remote = steps.push_tag(MAIN, tag)
    except GitError as error:
        raise GitError(f"{error} -- {tag} is tagged at {sha}, it is not pushed") from error
    return f"pushed {tag} to {remote}\n"


def _bumped(work_tree: WorkTree, tag: str, config: Config, run_step: RunGate) -> str:
    """Run the bump of the delivery and, when it made a commit, push main; the lines it says.

    Raises ReleaseError for a bump refused, and GitError saying the version is bumped and main
    is not pushed, no tag made, when git refuses the push.
    """
    try:
        bumped = bump_release(config.delivery.bump, work_tree, tag, run_step)
    except BumpError as error:
        raise ReleaseError(str(error)) from error
    said = bump_said(bumped)
    if not (config.delivery.push and isinstance(bumped, Committed)):
        return said
    try:
        remote = work_tree.landing.push(MAIN)
    except GitError as error:
        raise GitError(f"{error} -- {MAIN} is not pushed, {tag} is not made") from error
    return f"{said}pushed {MAIN} to {remote}\n"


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
    if named is None and bump_asked is None and not yes:
        return plan(version_text(next_version(last, bump)), bump, since)
    if named is None:
        tag = version_text(next_version(last, bump_asked or bump))
    else:
        tag = version_text(named)
    bumped = _bumped(work_tree, tag, config, run_step)
    sha = steps.make_tag(tag, f"release {tag}", MAIN)
    lines = f"{bumped}tagged {tag} at {sha}\n{_pushed_tag(steps, tag, sha, config)}"
    lines += verified_by_release(by_release, tag)
    installed = installed_at_release(tag, work_tree, run_step, store, record, config)
    return replace(installed, out=lines + installed.out)


def tags_landing(tag: TagAt, alone: bool, closes: bool) -> bool:
    """Whether a landing tags main under that word of `delivery.tag`.

    `alone` says the work item stands alone, under no Feature; `closes` that its completion
    completes a Feature. A work item under a Feature that it does not close never tags.
    """
    match tag:
        case TagAt.NONE:
            return False
        case TagAt.FEATURE_CLOSE:
            return closes
        case TagAt.CLOSE:
            return closes or alone
        case _ as unreachable:
            assert_never(unreachable)


def release_landing(kind: Kind, sha: str, store: Store, steps: ReleaseSteps, config: Config) -> str:
    """Tag main for the landing of a work item of that kind at that commit; the lines it says.

    The tag the last v* tag is when it holds the commit, as a landing taken up finds it: none is
    made. Otherwise the next version is made on main, counting the kinds completed since the last
    tag and the kind landed, which the record does not list completed yet. Under the push of the
    delivery the tag is pushed, a tag taken up again. Raises GitError saying main is not tagged
    when git refuses the tag, and that the tag is made and not pushed when it refuses the push.
    """
    last = last_version(steps.find_tags(RELEASE_TAGS))
    if last is not None and steps.holds_commit(version_text(last), sha):
        tag, at = version_text(last), sha
    else:
        bump = bump_of([*kinds_since(store, last, steps), kind])
        tag = version_text(next_version(last, bump or Bump.PATCH))
        try:
            at = steps.make_tag(tag, f"release {tag}", MAIN)
        except GitError as error:
            raise GitError(f"{error} -- {MAIN} is not tagged {tag}") from error
    return f"tagged {tag} at {at}\n{_pushed_tag(steps, tag, at, config)}"
