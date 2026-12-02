"""The git steps of fgraph sync: each an adapter that runs git in a work tree, on its branch.

Whether the work tree holds a change not committed, whether its head holds the commits of a
branch, the merge of a branch into it and its head. Each raises GitError naming the command when
git refuses it.
"""

from pathlib import Path

from flowgraph.development.branch import MAIN
from flowgraph.development.git_command import GitError, run_git


def uncommitted(work_tree: Path) -> list[str]:
    """Adapter: the tracked files changed since HEAD, staged or not; an untracked one is not."""
    return run_git(work_tree, "diff", "--name-only", "HEAD").splitlines()


def holds(work_tree: Path, branch: str) -> bool:
    """Adapter: True when HEAD holds every commit of the branch.

    Raises GitError naming the command when git cannot tell, as of a branch that is none.
    """
    return run_git(work_tree, "rev-list", "--count", f"HEAD..refs/heads/{branch}") == "0"


def conflicted_files(work_tree: Path) -> list[str]:
    """Adapter: the files in conflict of the merge held in the work tree, as git lists them."""
    return run_git(work_tree, "diff", "--name-only", "--diff-filter=U").splitlines()


def merge_branch(work_tree: Path, branch: str, message: str) -> list[str]:
    """Adapter: merge the branch into the work tree by one merge commit under the message.

    Never a fast-forward. Answers [] once the merge commit is made; on a conflict the merge is
    aborted, the work tree as it was, and the files in conflict are answered. Raises GitError
    when git refuses with no file in conflict, as for an untracked file the merge would overwrite.
    """
    try:
        run_git(
            work_tree,
            "merge",
            "--no-ff",
            "--no-edit",
            "--quiet",
            "--message",
            message,
            f"refs/heads/{branch}",
        )
    except GitError:
        files = run_git(work_tree, "diff", "--name-only", "--diff-filter=U").splitlines()
        if not files:
            raise
        run_git(work_tree, "merge", "--abort")  # a file in conflict means a merge is held
        return files
    return []


def behind_main(work_tree: Path, branch: str, inside: Path) -> list[str]:
    """Adapter: the files outside the directory `inside` that main changed since the branch.

    As paths from the top, in the order git lists them: the diff of the merge base of main and
    the branch against main, keeping a file only when its content on main differs from the
    branch's, so the squash commit of the branch's own work lists none (B-0067). Raises
    GitError naming the command when git refuses.
    """
    prefix = f"{inside.as_posix()}/"
    changed = run_git(work_tree, "diff", "--name-only", f"refs/heads/{branch}...{MAIN}")
    against = run_git(work_tree, "diff", "--name-only", f"refs/heads/{branch}", MAIN)
    differs = set(against.splitlines())
    return [
        file for file in changed.splitlines() if not file.startswith(prefix) and file in differs
    ]


def head_of(work_tree: Path) -> str:
    """Adapter: the short sha of HEAD."""
    return run_git(work_tree, "rev-parse", "--short", "HEAD")
