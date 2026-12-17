"""The delivery of a landing: the pushes of main and the tag, each refused with the way back.

`[delivery]` of the configuration says what a landing takes beside the merge: main pushed to the
branch it tracks, and main tagged with its version. Each step raises the GitError git gave it,
with the work item and the commit the landing came to, so a landing refused says how far it came.
A main that tracks no branch of a remote is refused by `check_main_tracked`, before any merge.
A landing through a pull request pushes the branch of the work item instead, by `requested`.
"""

from collections.abc import Callable

from flowgraph.development.approval import release_held
from flowgraph.development.branch import MAIN
from flowgraph.development.commit import WorkTree
from flowgraph.development.git import GitError
from flowgraph.development.way import LandError
from flowgraph.record import DELIVERY_PUSH, Config
from flowgraph.record.config_key import DELIVERY_MAIN

# The marker in the words of the remote when its policy refuses a push of main (Azure DevOps).
POLICY_MARKER = "TF402455"


def check_main_tracked(item: str, work_tree: WorkTree) -> None:
    """Check main tracks a branch of a remote, before a landing that pushes its merges.

    Raises LandError naming the work item and the remote main lacks, when it tracks none; nothing
    is merged before the check.
    """
    try:
        work_tree.landing.upstream(MAIN)
    except GitError as error:
        raise LandError(
            f"{item} cannot land: {error} -- run git push --set-upstream <remote> {MAIN}, "
            f"or fgraph config set {DELIVERY_PUSH} false"
        ) from error


def pushed(item: str, sha: str, work_tree: WorkTree) -> None:
    """Push main once the landing is whole, to carry the write that completes the work item.

    Raises GitError saying the work item is landed and main is not pushed, and the command that
    pushes main by hand, when git refuses it.
    """
    try:
        work_tree.landing.push(MAIN)
    except GitError as error:
        landed = f"{item} is landed at {sha}, {MAIN} is not pushed"
        if policy_refused(error):
            key = _policy_key(_remote(work_tree))
            raise GitError(f"{error} -- {landed}\n{key}, then run fgraph record push") from error
        raise GitError(f"{error} -- {landed} -- {_push_by_hand(work_tree)}") from error


def pushed_at_merge(item: str, sha: str, work_tree: WorkTree) -> str:
    """Push main once the merge is made; the line that names the remote it is pushed to.

    Raises GitError saying main is not pushed, the work item merged and not completed, and that
    `fgraph land` run again takes it up, when git refuses it; a policy refusal ends on a line of
    its own that names the case and the key.
    """
    try:
        remote = work_tree.landing.push(MAIN)
    except GitError as error:
        line = _policy_line(item, error, work_tree)
        raise GitError(f"{error} -- {MAIN} is not pushed -- {_merged(item, sha)}{line}") from error
    return f"pushed {MAIN} to {remote}\n"


def release_unpushed(tag: str, error: GitError, work_tree: WorkTree, config: Config) -> GitError:
    """The refusal of a release whose main git would not push before its tag: the words of git,
    that main is not pushed and the tag is not made, then the way back.

    A policy refusal ends on a line of its own that names the key, since the push by hand is
    refused too; any other ends on the command that pushes main. Both end on the command that
    takes the release up again, with --approved where the developer approves a release.
    """
    again = f"fgraph release --version {tag}{' --approved' if release_held(config) else ''}"
    said = f"{error} -- {MAIN} is not pushed, {tag} is not made"
    try:
        remote, _ = work_tree.landing.upstream(MAIN)
    except GitError:
        return GitError(
            f"{said} -- run git push --set-upstream <remote> {MAIN}, or fgraph config set "
            f"{DELIVERY_PUSH} false, then run {again}"
        )
    if policy_refused(error):
        return GitError(f"{said}\n{_policy_key(remote)}, then run {again}")
    return GitError(f"{said} -- {_push_by_hand(work_tree)}, then run {again}")


def policy_refused(error: GitError) -> bool:
    """Whether git refused a push for a policy of the remote, by the marker in its words."""
    return POLICY_MARKER in str(error)


def _policy_line(item: str, error: GitError, work_tree: WorkTree) -> str:
    """The line of its own a push of main the policy of the remote refused ends with; else empty."""
    if not policy_refused(error):
        return ""
    return f"\n{_policy_key(_remote(work_tree))}, then run fgraph land {item} again"


def _policy_key(remote: str) -> str:
    """The case of a push of main the remote takes by pull request alone, and the keys it is
    answered by."""
    return (
        f"{remote} takes changes of {MAIN} by pull request alone: set {DELIVERY_MAIN} = "
        '"pull-request", development.merge = "pull-request" and tracker.name with fgraph config set'
    )


def _remote(work_tree: WorkTree) -> str:
    """The name of the remote main tracks, read from git."""
    remote, _ = work_tree.landing.upstream(MAIN)
    return remote


def tagged_at_merge(item: str, sha: str, tag: Callable[[], str]) -> str:
    """Tag main once the merge is made, before the write that completes; what the tag says.

    Raises GitError saying the work item is merged and not completed, and that `fgraph land` run
    again takes it up, when git refuses the tag or its push.
    """
    try:
        return tag()
    except GitError as error:
        raise GitError(f"{error} -- {_merged(item, sha)}") from error


def requested(item: str, branch: str, work_tree: WorkTree) -> str:
    """Push the branch of a landing through a pull request; the lines that say what comes next.

    The branch goes, under its own name, to the remote main tracks; fgraph opens no pull request
    and names the command that does. Raises GitError saying the branch is not pushed and the
    work item is not landed when git refuses the push, as for a main that tracks no remote.
    """
    try:
        remote = work_tree.landing.publish(branch, MAIN)
    except GitError as error:
        raise GitError(f"{error} -- {branch} is not pushed, {item} is not landed") from error
    again = f"run fgraph land {item} again once {MAIN} holds its pull request merged"
    return (
        f"pushed {branch} to {remote}\n"
        f"open its pull request: gh pr create --base {MAIN} --head {branch}\n"
        f"{item} is not completed: {again}\n"
    )


def _push_by_hand(work_tree: WorkTree) -> str:
    """The command that pushes main to the branch it tracks, the remote and ref read from git."""
    remote, ref = work_tree.landing.upstream(MAIN)
    return f"run git push {remote} refs/heads/{MAIN}:{ref}"


def _merged(item: str, sha: str) -> str:
    """The way back of a landing refused after its merge: it is not completed, land it again."""
    return f"{item} is merged at {sha} and not completed -- run fgraph land {item} again"
