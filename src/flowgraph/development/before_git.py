"""The git reads of the red proof of a Task (B-0047): a first-parent history, a commit apart.

fgraph complete finds the first work commit of a Task in the first-parent history of the commit
it is given, and runs the check at the parent of that commit, checked out in a worktree of its
own that is removed after. Both run git through run_git.
"""

import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path

from flowgraph.development.git_command import run_git

# The separator git writes between the sha and the subject of a commit, from %x1f.
UNIT = "\x1f"


def first_parent_subjects(work_tree: Path, commit: str) -> list[tuple[str, str]]:
    """Adapter: the sha and subject of each commit of the first-parent history, oldest first.

    A merge is read as one commit; what it brought from another branch is not read. Raises
    GitError naming the git log when git does not know the commit.
    """
    shown = run_git(work_tree, "log", "--first-parent", "--reverse", "--format=%H%x1f%s", commit)
    pairs = [line.split(UNIT, 1) for line in shown.splitlines()]
    return [(sha, subject) for sha, subject in pairs]


@contextmanager
def checked_out_with_tests(
    work_tree: Path, parent: str, commit: str, paths: Sequence[str]
) -> Iterator[Path]:
    """Adapter: check the parent out, its files under the paths replaced by those of the commit.

    A file under the paths that the commit deletes is gone, one it adds is there; yield the
    path. The worktree is removed after, even when the body raises. Raises GitError naming the
    git command when git refuses a step.
    """
    with checked_out_at(work_tree, parent) as path:
        run_git(path, "rm", "-rq", "--ignore-unmatch", "--", *paths)
        shown = run_git(path, "ls-tree", "-r", "--name-only", commit, "--", *paths)
        if shown:
            run_git(path, "checkout", commit, "--", *shown.splitlines())
        yield path


@contextmanager
def checked_out_at(work_tree: Path, commit: str) -> Iterator[Path]:
    """Adapter: check the commit out detached in a temporary directory; yield its path.

    The worktree is removed after, even when the body raises. Raises GitError naming the git
    command when git refuses the check out or the remove.
    """
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "before"
        run_git(work_tree, "worktree", "add", "--quiet", "--detach", str(path), commit)
        try:
            yield path
        finally:
            run_git(work_tree, "worktree", "remove", "--force", str(path))
