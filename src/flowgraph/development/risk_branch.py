"""The branch of a Risk closed with an answer: refused while it holds a change.

The close writes the record of main alone and merges nothing (S-0327), so a worktree that holds a
change not committed would lose it, and a branch with no worktree would lose the Tasks completed
there.
"""

from pathlib import Path

from flowgraph.development.commit import OpenGit
from flowgraph.development.way import LandError


def check_branch_clean(named: str, record: Path, open_git: OpenGit) -> None:
    """Raise LandError when a branch of the Risk has no worktree, or its worktree holds a change.

    A change not committed, a file not tracked too, would be lost with the worktree. Nothing is
    written or removed; a record in no git work tree is not checked.
    """
    work_tree = open_git(record)
    if work_tree is None:
        return
    for branch in work_tree.find_branches(f"wi/{named}-*"):
        path = work_tree.find_worktree(branch)
        if path is None or not path.is_dir():
            raise LandError(
                f"{named} cannot be closed: {branch} has no worktree, and the Tasks it completed"
                f" are written there -- make it again with git worktree add PATH {branch}"
            )
        files = [] if (there := open_git(path)) is None else there.uncommitted_files()
        if files:
            raise LandError(
                f"{named} cannot be closed: the worktree of {branch} holds changes not committed:"
                f" {', '.join(files)} -- nothing is removed; commit each or take it back"
            )
