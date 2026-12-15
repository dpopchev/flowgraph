"""The git step of fgraph commit: commit the named files alone, a deletion among them."""

from collections.abc import Sequence
from pathlib import Path

from flowgraph.development.git_command import GitError, run_git


def short_sha(work_tree: Path, commit: str) -> str:
    """Adapter: the abbreviation git gives the commit, as `git rev-parse --short` does.

    Raises GitError when git refuses the commit.
    """
    return run_git(work_tree, "rev-parse", "--short", commit)


def commit_files(work_tree: Path, files: Sequence[Path], message: str) -> str:
    """Adapter: commit the files, relative to the work tree, alone with the message; its sha.

    Whatever else is staged or changed stays as it was and out of the commit. Raises GitError
    when git refuses a step; a commit refused leaves the files unstaged. A named path gone from
    the work tree gets no git add, which refuses it: git commit --only commits its deletion
    (B-0062). Files that exist and that git lists no change for make no commit, and the sha of
    HEAD is answered: git refuses such a commit with nothing to commit, which a write that
    returns a file to the commit of main is no failure of (B-0198).
    """
    named = [str(file) for file in files]
    present = [path for path in named if (work_tree / path).exists()]
    if present:
        run_git(work_tree, "add", "--", *present)
    if len(present) == len(named) and not run_git(
        work_tree, "status", "--porcelain", "-z", "--", *named
    ):
        run_git(work_tree, "reset", "--quiet", "--", *named)
        return run_git(work_tree, "rev-parse", "HEAD")
    try:
        run_git(work_tree, "commit", "--quiet", "--only", "--message", message, "--", *named)
    except GitError:
        run_git(work_tree, "reset", "--quiet", "--", *named)
        raise
    return run_git(work_tree, "rev-parse", "HEAD")
