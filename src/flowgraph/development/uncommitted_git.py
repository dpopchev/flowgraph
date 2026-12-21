"""The files the next commit of a work tree can hold, read before it is made (S-0153)."""

from pathlib import Path

from flowgraph.development.git_command import GitError, run_git


def uncommitted_files(work_tree: Path) -> list[str]:
    """Adapter: the files changed in the work tree and not committed, as paths from its top.

    The tracked files changed since HEAD, staged or not, and the files git neither tracks nor
    ignores; sorted, each once. A staged rename is listed by both paths (B-0062). Raises
    GitError naming the command when git refuses, as `git diff HEAD` does in a repository
    with no commit.
    """
    tracked = run_git(work_tree, "diff", "--name-only", "--no-renames", "-z", "HEAD")
    untracked = run_git(
        work_tree, "ls-files", "--others", "--exclude-standard", "--full-name", "-z"
    )
    parts = (*tracked.split("\0"), *untracked.split("\0"))
    return sorted({part for part in parts if part})


def uncommitted_beside_merge(work_tree: Path) -> list[str]:
    """Adapter: the files changed in the work tree beside the merge it holds, as paths from its top.

    While MERGE_HEAD exists the tracked files are compared with the tree the merge gives
    (git merge-tree --write-tree HEAD MERGE_HEAD) in place of HEAD, so what the merge staged is
    left out and a file changed beside it or after it is named; the files git neither tracks nor
    ignores are listed as uncommitted_files does. With no merge held, or one in conflict that
    gives no tree, it answers as uncommitted_files (B-0248).
    """
    try:
        run_git(work_tree, "rev-parse", "--quiet", "--verify", "MERGE_HEAD")
        tree = run_git(work_tree, "merge-tree", "--write-tree", "HEAD", "MERGE_HEAD")
    except GitError:
        return uncommitted_files(work_tree)
    tracked = run_git(work_tree, "diff", "--name-only", "--no-renames", "-z", tree.split()[0])
    untracked = run_git(
        work_tree, "ls-files", "--others", "--exclude-standard", "--full-name", "-z"
    )
    parts = (*tracked.split("\0"), *untracked.split("\0"))
    return sorted({part for part in parts if part})


def branch_files(work_tree: Path, trunk: str) -> list[str]:
    """Adapter: the files changed between the merge base of HEAD with the trunk and HEAD.

    As paths from its top, sorted, each once; the commits of the branch alone,
    never what the trunk gained since. A file the branch renamed is listed by both paths
    (B-0213), as a staged rename is. Raises GitError naming the command when git refuses, as
    when the trunk branch does not exist.
    """
    names = run_git(work_tree, "diff", "--name-only", "--no-renames", "-z", f"{trunk}...HEAD")
    return sorted({part for part in names.split("\0") if part})
