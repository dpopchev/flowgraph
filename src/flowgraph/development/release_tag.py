"""The tag a landing makes on main, and the push of a tag under the delivery.

A landing tags main too (`release_landing`), before the write that completes its work item: the
version counts the kinds completed since the last tag and the kind landed, and a tag that holds
the commit of the landing, as a landing taken up finds, is the tag of it and is not made again.
It asks no answer of `fgraph verify`.
"""

from typing import assert_never

from flowgraph.development.branch import MAIN
from flowgraph.development.commit import ReleaseSteps
from flowgraph.development.git import GitError
from flowgraph.development.release_since import kinds_since
from flowgraph.development.tag_git import TagPushError
from flowgraph.development.version import Bump, bump_of, last_version, next_version, version_text
from flowgraph.record import Config
from flowgraph.record.layers import TagAt
from flowgraph.store.store import Store
from flowgraph.work_item import Kind

# The tags a release reads and makes.
RELEASE_TAGS = "v*"


def pushed_tag(steps: ReleaseSteps, tag: str, sha: str, config: Config) -> str:
    """Push the tag of the commit under the push of the delivery; the line that names the remote.

    Nothing is said without the push. Raises GitError saying the tag is made and not pushed, and
    the command that pushes it when git refused the push of a remote it knows.
    """
    if not config.delivery.push:
        return ""
    try:
        remote = steps.push_tag(MAIN, tag)
    except GitError as error:
        by_hand = ""
        if isinstance(error, TagPushError):
            by_hand = f" -- run git push {error.remote} refs/tags/{tag}:refs/tags/{tag}"
        raise GitError(f"{error} -- {tag} is tagged at {sha}, it is not pushed{by_hand}") from error
    return f"pushed {tag} to {remote}\n"


def pushed_or_refused(steps: ReleaseSteps, tag: str, sha: str, config: Config) -> tuple[str, str]:
    """Push the tag as pushed_tag does; its line and the error line of a push git refuses.

    A refused push is answered, not raised, so the caller keeps the lines it holds and goes on.
    The error line is the words of pushed_tag after `fgraph: error: `, empty for a push taken.
    """
    try:
        return pushed_tag(steps, tag, sha, config), ""
    except GitError as error:
        return "", f"fgraph: error: {error}\n"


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


def landing_version(kind: Kind, store: Store, steps: ReleaseSteps) -> str:
    """The tag a landing of a work item of that kind makes: the next version after the last v* tag,
    counting the kinds completed since it and the kind landed."""
    last = last_version(steps.find_tags(RELEASE_TAGS))
    bump = bump_of([*kinds_since(store, last, steps), kind])
    return version_text(next_version(last, bump or Bump.PATCH))


def made_landing_tag(kind: Kind, sha: str, store: Store, steps: ReleaseSteps) -> tuple[str, str]:
    """Tag main for the landing of a work item of that kind at that commit; the tag and its sha.

    The tag the last v* tag is when it holds the commit, as a landing taken up finds it: none is
    made. Otherwise the next version is made on main, counting the kinds completed since the last
    tag and the kind landed, which the record does not list completed yet. Raises GitError saying
    main is not tagged when git refuses the tag.
    """
    last = last_version(steps.find_tags(RELEASE_TAGS))
    if last is not None and steps.holds_commit(version_text(last), sha):
        return version_text(last), sha
    tag = landing_version(kind, store, steps)
    try:
        return tag, steps.make_tag(tag, f"release {tag}", MAIN)
    except GitError as error:
        raise GitError(f"{error} -- {MAIN} is not tagged {tag}") from error


def release_landing(kind: Kind, sha: str, store: Store, steps: ReleaseSteps, config: Config) -> str:
    """Tag main for the landing of a work item of that kind at that commit; the lines it says.

    The tag is made as `made_landing_tag` does and, under the push of the delivery, pushed, a tag
    taken up again. Raises GitError saying main is not tagged when git refuses the tag, and that
    the tag is made and not pushed when it refuses the push.
    """
    tag, at = made_landing_tag(kind, sha, store, steps)
    return f"tagged {tag} at {at}\n{pushed_tag(steps, tag, at, config)}"
