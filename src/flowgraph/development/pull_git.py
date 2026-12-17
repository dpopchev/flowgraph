"""The git steps of a landing through a pull request: the url of the remote main tracks read, the
branch of the work item pushed, and main caught up with its remote once the pull request is
merged there."""

from contextlib import suppress
from pathlib import Path

from flowgraph.development.git import upstream_of
from flowgraph.development.git_command import GitError, run_git


def push_beside(work_tree: Path, branch: str, beside: str) -> str:
    """Adapter: push the branch, under its own name, to the remote the other branch tracks.

    Returns the name of that remote. Sets no upstream and writes no git config. Raises GitError
    when the other branch tracks none, and naming the command when git refuses the push.
    """
    remote, _ = upstream_of(work_tree, beside)
    run_git(work_tree, "push", "--quiet", remote, f"refs/heads/{branch}:refs/heads/{branch}")
    return remote


def remote_tip(work_tree: Path, branch: str, beside: str) -> str | None:
    """Adapter: the full sha the branch is at on the remote the other branch tracks, None when
    the remote holds none.

    Reads the remote with `git ls-remote`, so no fetch is made and no ref is written. Raises
    GitError when the other branch tracks none, and naming the command when git cannot reach it.
    """
    remote, _ = upstream_of(work_tree, beside)
    listed = run_git(work_tree, "ls-remote", remote, f"refs/heads/{branch}")
    return listed.split()[0] if listed else None


def delete_remote(work_tree: Path, branch: str, beside: str, tip: str) -> str:
    """Adapter: delete the branch from the remote the other branch tracks, where it is at tip.

    One push, `--force-with-lease=refs/heads/BRANCH:TIP` of the empty source, so a branch gone or
    moved since the read is refused by git (stale info) and none is deleted by mistake. Returns
    the name of the remote. Sets no upstream and writes no ref. Raises GitError when the other
    branch tracks none, and naming the command when git refuses the push.
    """
    remote, _ = upstream_of(work_tree, beside)
    ref = f"refs/heads/{branch}"
    run_git(work_tree, "push", "--quiet", f"--force-with-lease={ref}:{tip}", remote, f":{ref}")
    return remote


def catch_up(work_tree: Path, branch: str) -> str:
    """Adapter: fetch the branch the branch tracks, then merge it into the branch.

    The branch is the one checked out in the work tree. The merge is a fast-forward when it can be
    one, else a merge commit that keeps the commits the remote lacks. Returns the short sha the
    branch is then on. Raises GitError when it tracks none, and naming the command when git
    refuses the fetch or the merge, as on a conflict; the merge is then aborted, the branch as
    it was.
    """
    remote, ref = upstream_of(work_tree, branch)
    run_git(work_tree, "fetch", "--quiet", remote, ref)
    try:
        run_git(work_tree, "merge", "--quiet", "--no-edit", "FETCH_HEAD")
    except GitError:
        with suppress(GitError):
            run_git(work_tree, "merge", "--abort")
        raise
    return run_git(work_tree, "rev-parse", "--short", "HEAD")


def remote_url(work_tree: Path, beside: str) -> str:
    """Adapter: the url of the remote the branch tracks, as `git remote get-url` gives it.

    Raises GitError when the branch tracks none, and naming the command when git refuses it.
    """
    remote, _ = upstream_of(work_tree, beside)
    return run_git(work_tree, "remote", "get-url", remote)
